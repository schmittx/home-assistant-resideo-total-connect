"""Base class for Resideo Total Connect entities."""

from total_connect_client.location import TotalConnectLocation
from total_connect_client.zone import TotalConnectZone

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import TotalConnectDataUpdateCoordinator
from .util import (
    generate_device_identifier,
    get_location_device_manufacturer,
    get_location_device_model,
    get_location_device_name,
    get_zone_device_manufacturer,
    get_zone_device_model,
)


def location_device_info(location: TotalConnectLocation) -> dr.DeviceInfo:
    """Return the device info of a location's security panel."""
    device = location.devices[location.security_device_id]
    return dr.DeviceInfo(
        identifiers={generate_device_identifier(device.serial_number)},
        manufacturer=get_location_device_manufacturer(location=location),
        model=get_location_device_model(location=location),
        name=get_location_device_name(location=location),
        serial_number=device.serial_number,
    )


class TotalConnectEntity(CoordinatorEntity[TotalConnectDataUpdateCoordinator]):
    """Representation of a Total Connect entity."""

    _attr_has_entity_name = True


class TotalConnectLocationEntity(TotalConnectEntity):
    """Representation of a Total Connect location entity."""

    def __init__(
        self,
        coordinator: TotalConnectDataUpdateCoordinator,
        location: TotalConnectLocation,
    ) -> None:
        """Initialize the Total Connect location entity."""
        super().__init__(coordinator)
        self._location = location
        self.device = location.devices[location.security_device_id]
        self._attr_device_info = location_device_info(location)


class TotalConnectZoneEntity(TotalConnectEntity):
    """Representation of a Total Connect zone entity."""

    def __init__(
        self,
        coordinator: TotalConnectDataUpdateCoordinator,
        config_entry: ConfigEntry,
        location: TotalConnectLocation,
        zone: TotalConnectZone,
        key: str,
    ) -> None:
        """Initialize the Total Connect zone entity."""
        super().__init__(coordinator)
        self._location_id = location.location_id
        self._zone = zone
        self._attr_unique_id = f"{location.location_id}_{zone.zoneid}_{key}"
        # The zone platforms can be set up before the alarm panel has registered
        # the location device, so get or create it here to link to it.
        location_device = dr.async_get(coordinator.hass).async_get_or_create_from_info(
            config_entry_id=config_entry.entry_id,
            device_info=location_device_info(location),
        )
        self._attr_device_info = dr.DeviceInfo(
            identifiers={
                generate_device_identifier(
                    zone.sensor_serial_number or f"zone_{zone.zoneid}"
                )
            },
            manufacturer=get_zone_device_manufacturer(location=location, zone=zone),
            model=get_zone_device_model(location=location, zone=zone),
            name=zone.description.title(),
            serial_number=zone.sensor_serial_number,
            via_device_id=location_device.id,
        )
