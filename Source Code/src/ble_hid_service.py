"""
ble_hid_service.py — BLE HID over GATT (HOGP) Service for Windows

Uses WinRT GattServiceProvider to expose a standard BLE keyboard
that any BLE HID host (Android, iOS, etc.) can pair with and
receive keystrokes from — no app required on the host.

Architecture:
  - HID Service (0x1812) with Report Map, HID Info, Control Point, Input Report
  - Battery Service (0x180F) — static 100%
  - Advertising with service UUIDs

Does NOT capture keyboard input; that is the caller's responsibility.
"""
import asyncio
import logging
import uuid as _uuid
from typing import Callable, Optional

from winrt.windows.devices.bluetooth import BluetoothAdapter, BluetoothError
from winrt.windows.devices.bluetooth.genericattributeprofile import (
    GattServiceProvider,
    GattServiceProviderAdvertisingParameters,
    GattLocalCharacteristicParameters,
    GattLocalDescriptorParameters,
    GattCharacteristicProperties,
    GattProtectionLevel,
)
from winrt.windows.storage.streams import DataWriter

from hid_report import KEYBOARD_REPORT_MAP, build_shortcut_reports, text_to_hid_reports

log = logging.getLogger("airkeys.ble_hid")

# ---- Standard BLE UUIDs ----
UUID_HID_SERVICE        = _uuid.UUID("00001812-0000-1000-8000-00805f9b34fb")
UUID_BATTERY_SERVICE    = _uuid.UUID("0000180f-0000-1000-8000-00805f9b34fb")
UUID_HID_INFORMATION    = _uuid.UUID("00002a4a-0000-1000-8000-00805f9b34fb")
UUID_REPORT_MAP         = _uuid.UUID("00002a4b-0000-1000-8000-00805f9b34fb")
UUID_HID_CONTROL_POINT  = _uuid.UUID("00002a4c-0000-1000-8000-00805f9b34fb")
UUID_REPORT             = _uuid.UUID("00002a4d-0000-1000-8000-00805f9b34fb")
UUID_REPORT_REFERENCE   = _uuid.UUID("00002908-0000-1000-8000-00805f9b34fb")
UUID_BATTERY_LEVEL      = _uuid.UUID("00002a19-0000-1000-8000-00805f9b34fb")
UUID_PROTOCOL_MODE      = _uuid.UUID("00002a4e-0000-1000-8000-00805f9b34fb")


def _write_bytes(data: bytes):
    """Helper: create an IBuffer from bytes."""
    w = DataWriter()
    w.write_bytes(data)
    return w.detach_buffer()


class BleHidService:
    """
    Manages the BLE GATT server lifecycle for a HOGP keyboard peripheral.

    Usage:
        service = BleHidService()
        await service.start()
        # ... later, when a host is connected:
        await service.send_report(report_bytes)
        # ... when done:
        await service.stop()
    """

    def __init__(self, on_subscriber_change: Optional[Callable] = None):
        self._hid_provider: Optional[GattServiceProvider] = None
        self._battery_provider: Optional[GattServiceProvider] = None
        self._input_report_char = None
        self._on_subscriber_change = on_subscriber_change
        self._is_advertising = False
        self._has_subscribers = False
        self._current_subscriber_id: Optional[str] = None
        self._connected_devices: list[dict] = []
        self._sent_reports: int = 0
        self._failed_reports: int = 0
        self._send_lock: Optional[asyncio.Lock] = None

    @staticmethod
    def _secure_protection_level():
        """Require an authenticated, encrypted LE link for HID interaction."""
        return GattProtectionLevel.ENCRYPTION_AND_AUTHENTICATION_REQUIRED

    @property
    def sent_reports(self) -> int:
        """Total successfully delivered HID reports."""
        return self._sent_reports

    @property
    def failed_reports(self) -> int:
        """Total failed HID report deliveries."""
        return self._failed_reports

    @property
    def current_subscriber_id(self) -> Optional[str]:
        """First connected host ID, retained for backwards compatibility."""
        return self._current_subscriber_id

    @property
    def connected_devices(self) -> list[dict]:
        """Snapshot of every active host subscribed to the shared HID report characteristic."""
        return [dict(device) for device in self._connected_devices]

    def _snapshot_subscribers(self, characteristic=None) -> list[dict]:
        """Read all active GATT subscribers; HID notifications are broadcast to this set."""
        if characteristic is None:
            characteristic = self._input_report_char
        if characteristic is None:
            return []
        try:
            clients = characteristic.subscribed_clients
            count = getattr(clients, "size", None)
            if count is None:
                count = len(clients)
        except Exception as exc:
            log.debug("Could not read BLE subscriber collection: %s", exc)
            return []

        devices = []
        seen = set()
        for index in range(count):
            try:
                client = clients.get_at(index) if hasattr(clients, "get_at") else clients[index]
                session = getattr(client, "session", None)
                if session is not None:
                    status = getattr(session, "session_status", None)
                    status_value = getattr(status, "value", status if isinstance(status, int) else None)
                    if status_value == 0:
                        continue
                    device_info = getattr(session, "device_id", None)
                else:
                    device_info = getattr(client, "device_id", None)
                raw_id = getattr(device_info, "id", device_info)
                if raw_id is None:
                    continue
                device_id = str(raw_id)
                if device_id in seen:
                    continue
                seen.add(device_id)
                name = getattr(device_info, "name", None) or getattr(client, "name", None)
                devices.append({"id": device_id, "name": str(name) if name else "", "connected": True})
            except Exception as exc:
                log.debug("Could not inspect BLE subscriber %d: %s", index, exc)
                continue
        return devices

    # ---- Public API ----

    async def start(self) -> None:
        """Initialize GATT services and start advertising."""
        log.info("Checking adapter capabilities...")
        adapter = await BluetoothAdapter.get_default_async()
        if adapter is None:
            raise RuntimeError("No Bluetooth adapter found.")
        if not adapter.is_peripheral_role_supported:
            raise RuntimeError("Bluetooth adapter does not support peripheral role.")
        if not adapter.is_advertisement_offload_supported:
            log.warning("Advertisement offload not supported; advertising may not work.")
        log.info("Adapter OK — peripheral role supported.")

        try:
            await self._create_hid_service()
            await self._create_battery_service()
            self._start_advertising()
            log.info("BLE HID keyboard is now advertising. Pair from your phone.")
        except Exception as e:
            log.error(f"GATT server initialization failed: {e}. Performing startup cleanup...")
            await self.stop()
            raise

    async def stop(self) -> None:
        """Stop advertising, release held keys, and tear down services cleanly."""
        try:
            await self.ensure_keys_released(retries=2, delay=0.02)
        except Exception as e:
            log.debug(f"Could not send release during stop: {e}")

        if self._hid_provider and self._is_advertising:
            try:
                self._hid_provider.stop_advertising()
            except Exception as e:
                log.debug(f"Error stopping HID advertising: {e}")
        if self._battery_provider:
            try:
                self._battery_provider.stop_advertising()
            except Exception:
                pass
        self._is_advertising = False
        self._has_subscribers = False
        self._current_subscriber_id = None
        self._connected_devices = []
        self._hid_provider = None
        self._battery_provider = None
        self._input_report_char = None
        log.info("Stopped advertising and cleaned up GATT services.")

    async def ensure_keys_released(self, retries: int = 3, delay: float = 0.03) -> bool:
        """
        Actively flush an all-zero HID release report with retries to prevent stuck keys on disconnect.
        """
        if not self.has_subscribers or self._input_report_char is None:
            return False
        release_report = b"\x00" * 8
        sent_any = False
        for attempt in range(retries):
            try:
                sent = await self.send_report(release_report)
                if sent:
                    sent_any = True
                if attempt < retries - 1:
                    await asyncio.sleep(delay)
            except Exception as e:
                log.debug(f"Release retry {attempt + 1} failed: {e}")
        return sent_any

    async def send_report(self, report: bytes) -> bool:
        """
        Send an 8-byte keyboard HID report to connected host(s).
        Returns True if at least one notification was successfully sent and acknowledged.
        """
        if len(report) != 8:
            raise ValueError("HID keyboard reports must be exactly 8 bytes.")
        if self._input_report_char is None:
            log.warning("Input report characteristic not initialized.")
            return False
        if self._send_lock is None:
            self._send_lock = asyncio.Lock()
        async with self._send_lock:
            try:
                subscribers = self._input_report_char.subscribed_clients
                if subscribers is None or subscribers.size == 0:
                    return False

                # Verify active sessions if accessible
                all_closed = True
                for i in range(subscribers.size):
                    client = (
                        subscribers.get_at(i)
                        if hasattr(subscribers, "get_at")
                        else (subscribers[i] if hasattr(subscribers, "__getitem__") else None)
                    )
                    if client is not None:
                        try:
                            session = getattr(client, "session", None)
                            if session is not None:
                                status = getattr(session, "session_status", None)
                                # In WinRT: GattSessionStatus.CLOSED == 0, GattSessionStatus.ACTIVE == 1
                                status_val = getattr(status, "value", int(status) if isinstance(status, int) else None)
                                if status_val == 0:  # Explicitly CLOSED
                                    continue
                        except Exception:
                            pass
                    all_closed = False
                    break

                if all_closed and subscribers.size > 0:
                    log.warning("No active GATT sessions found among subscribers (all sessions closed).")
                    self._failed_reports += 1
                    return False

                results = await self._input_report_char.notify_value_async(_write_bytes(report))

                # Check results from WinRT if present
                if results is not None and hasattr(results, "__iter__"):
                    outcomes = list(results)
                    successful = 0
                    for res in outcomes:
                        status = getattr(res, "status", None)
                        status_val = getattr(status, "value", status)
                        if status_val == 0:
                            successful += 1
                        elif status_val == 3:  # ACCESS_DENIED
                            log.error("Bluetooth notification ACCESS_DENIED: host is not paired or authenticated.")
                        elif status_val == 1:  # UNREACHABLE
                            log.warning("Bluetooth notification UNREACHABLE: host disconnected.")
                        elif status_val == 2:  # PROTOCOL_ERROR
                            log.error("Bluetooth notification PROTOCOL_ERROR.")
                    if outcomes and successful == 0:
                        self._failed_reports += 1
                        return False
                    if outcomes and successful < len(outcomes):
                        self._failed_reports += 1
                        log.warning(
                            "HID report reached %d of %d subscribed devices.",
                            successful,
                            len(outcomes),
                        )

                self._sent_reports += 1
                return True
            except Exception as e:
                self._failed_reports += 1
                log.error("Failed to send HID report: %s", e)
                return False

    async def send_shortcut(self, shortcut: str, hold_duration: float = 0.05) -> bool:
        """
        Send a keyboard shortcut combo (e.g. 'ctrl+c', 'ctrl+v', 'copy', 'paste').
        Presses the key combo, waits hold_duration, then releases all keys.
        Returns True if the report was sent to a subscribed host.
        """
        press_report, release_report = build_shortcut_reports(shortcut)
        sent = await self.send_report(press_report)
        if sent:
            await asyncio.sleep(hold_duration)
            await self.send_report(release_report)
        return sent

    async def send_text(self, text: str, key_delay: float = 0.015) -> int:
        """
        Send text keystroke by keystroke over BLE HID.
        Returns the number of successfully sent characters.
        """
        pairs = text_to_hid_reports(text)
        if not pairs:
            return 0
        count = 0
        for press, release in pairs:
            sent = await self.send_report(press)
            if not sent:
                break
            if key_delay > 0:
                await asyncio.sleep(key_delay)
            await self.send_report(release)
            if key_delay > 0:
                await asyncio.sleep(key_delay)
            count += 1
        return count



    @property
    def has_subscribers(self) -> bool:
        """True if at least one host is subscribed to input reports."""
        if self._input_report_char is None:
            return False
        try:
            subs = self._input_report_char.subscribed_clients
            return subs is not None and subs.size > 0
        except Exception:
            return False

    # ---- Internal: HID Service ----

    async def _create_hid_service(self) -> None:
        result = await GattServiceProvider.create_async(UUID_HID_SERVICE)
        if result.service_provider is None:
            raise RuntimeError(f"Failed to create HID service provider: {result.error}")
        self._hid_provider = result.service_provider
        service = self._hid_provider.service

        # 1. HID Information (0x2A4A) — Read
        params = GattLocalCharacteristicParameters()
        params.characteristic_properties = GattCharacteristicProperties.READ
        params.read_protection_level = self._secure_protection_level()
        # bcdHID = 1.11, bCountryCode = 0, Flags = 0x02 (normally connectable)
        params.static_value = _write_bytes(bytes([0x11, 0x01, 0x00, 0x02]))
        r = await service.create_characteristic_async(UUID_HID_INFORMATION, params)
        if r.characteristic is None:
            raise RuntimeError("Failed to create HID Information characteristic.")
        log.debug("Created HID Information characteristic.")

        # 2. Report Map (0x2A4B) — Read
        params = GattLocalCharacteristicParameters()
        params.characteristic_properties = GattCharacteristicProperties.READ
        params.read_protection_level = self._secure_protection_level()
        params.static_value = _write_bytes(KEYBOARD_REPORT_MAP)
        r = await service.create_characteristic_async(UUID_REPORT_MAP, params)
        if r.characteristic is None:
            raise RuntimeError("Failed to create Report Map characteristic.")
        log.debug("Created Report Map characteristic.")

        # 3. HID Control Point (0x2A4C) — Write Without Response
        params = GattLocalCharacteristicParameters()
        params.characteristic_properties = GattCharacteristicProperties.WRITE_WITHOUT_RESPONSE
        params.write_protection_level = self._secure_protection_level()
        r = await service.create_characteristic_async(UUID_HID_CONTROL_POINT, params)
        if r.characteristic is None:
            raise RuntimeError("Failed to create HID Control Point characteristic.")
        log.debug("Created HID Control Point characteristic.")

        # 4. Protocol Mode (0x2A4E) — Read, Write Without Response
        params = GattLocalCharacteristicParameters()
        params.characteristic_properties = (
            GattCharacteristicProperties.READ |
            GattCharacteristicProperties.WRITE_WITHOUT_RESPONSE
        )
        params.read_protection_level = self._secure_protection_level()
        params.write_protection_level = self._secure_protection_level()
        # Protocol Mode: 0x01 = Report Protocol
        params.static_value = _write_bytes(bytes([0x01]))
        r = await service.create_characteristic_async(UUID_PROTOCOL_MODE, params)
        if r.characteristic is None:
            log.warning("Could not create Protocol Mode characteristic (non-fatal).")
        else:
            log.debug("Created Protocol Mode characteristic.")

        # 5. Input Report (0x2A4D) — Read, Notify
        params = GattLocalCharacteristicParameters()
        params.characteristic_properties = (
            GattCharacteristicProperties.READ |
            GattCharacteristicProperties.NOTIFY
        )
        # Windows enforces this protection level for access to the local
        # characteristic/CCCD. Reports are never notified until a client has
        # subscribed with authentication & encryption.
        params.read_protection_level = self._secure_protection_level()
        params.write_protection_level = self._secure_protection_level()
        r = await service.create_characteristic_async(UUID_REPORT, params)
        if r.characteristic is None:
            raise RuntimeError("Failed to create Input Report characteristic.")
        self._input_report_char = r.characteristic

        # Add Report Reference descriptor (Report ID=0, Type=Input=1)
        desc_params = GattLocalDescriptorParameters()
        desc_params.read_protection_level = self._secure_protection_level()
        desc_params.write_protection_level = self._secure_protection_level()
        desc_params.static_value = _write_bytes(bytes([0x00, 0x01]))
        dr = await self._input_report_char.create_descriptor_async(
            UUID_REPORT_REFERENCE, desc_params
        )
        if dr.descriptor is None:
            log.warning("Could not create Report Reference descriptor.")
        else:
            log.debug("Created Report Reference descriptor on Input Report.")

        # Subscribe to subscriber changes
        def _on_subscribers_changed(sender, args):
            devices = self._snapshot_subscribers(sender)
            has = bool(devices)
            # Keep the legacy primary ID while exposing the complete subscriber set.
            subscriber_id = devices[0]["id"] if devices else None
            previous_ids = {item["id"] for item in self._connected_devices}
            current_ids = {item["id"] for item in devices}
            changed = (
                has != self._has_subscribers
                or subscriber_id != self._current_subscriber_id
                or current_ids != previous_ids
            )
            self._has_subscribers = has
            self._current_subscriber_id = subscriber_id
            self._connected_devices = devices
            if changed:
                log.info(
                    "BLE HID subscribers changed: %d active device(s): %s",
                    len(devices),
                    ", ".join(item["id"] for item in devices) or "none",
                )
                if self._on_subscriber_change:
                    try:
                        self._on_subscriber_change(has, subscriber_id)
                    except TypeError:
                        self._on_subscriber_change(has)

        self._input_report_char.add_subscribed_clients_changed(_on_subscribers_changed)
        log.info("HID Service created with all characteristics.")

    # ---- Internal: Battery Service ----

    async def _create_battery_service(self) -> None:
        """Create a simple Battery Service reporting 100%. Some hosts require this."""
        try:
            result = await GattServiceProvider.create_async(UUID_BATTERY_SERVICE)
            if result.service_provider is None:
                log.warning(f"Battery service creation failed: {result.error}. Continuing without it.")
                return
            self._battery_provider = result.service_provider
            service = self._battery_provider.service

            params = GattLocalCharacteristicParameters()
            params.characteristic_properties = (
                GattCharacteristicProperties.READ |
                GattCharacteristicProperties.NOTIFY
            )
            params.read_protection_level = GattProtectionLevel.PLAIN
            params.static_value = _write_bytes(bytes([100]))  # 100%

            r = await service.create_characteristic_async(UUID_BATTERY_LEVEL, params)
            if r.characteristic is None:
                log.warning("Could not create Battery Level characteristic.")
                return

            # Start advertising battery service too
            adv_params = GattServiceProviderAdvertisingParameters()
            adv_params.is_discoverable = True
            adv_params.is_connectable = True
            self._battery_provider.start_advertising_with_parameters(adv_params)
            log.debug("Battery Service created and advertising.")
        except Exception as e:
            log.warning(f"Battery service setup failed (non-fatal): {e}")

    # ---- Internal: Advertising ----

    def _start_advertising(self) -> None:
        if self._hid_provider is None:
            raise RuntimeError("HID service provider not initialized.")
        adv_params = GattServiceProviderAdvertisingParameters()
        adv_params.is_discoverable = True
        adv_params.is_connectable = True
        self._hid_provider.start_advertising_with_parameters(adv_params)
        self._is_advertising = True
        log.info("HID Service advertising started.")
