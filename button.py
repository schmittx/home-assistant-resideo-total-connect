"""Support for Resideo Total Connect button entities."""

from collections.abc import Callable
from dataclasses import dataclass
import logging
from typing import override

from total_connect_client.location import TotalConnectLocation
from total_connect_client.zone import TotalConnectZone

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import TotalConnectConfigEntry, TotalConnectDataUpdateCoordinator
from .entity import TotalConnectLocationEntity, TotalConnectZoneEntity

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True, kw_only=True)
class TotalConnectButtonEntityDescription(ButtonEntityDescription):
    """Class to describe a Total Connect button entity."""

    entity_category: str[EntityCategory] | None = EntityCategory.DIAGNOSTIC
    press_fn: Callable[[TotalConnectLocation], None]


BUTTONS: tuple[TotalConnectButtonEntityDescription, ...] = (
    TotalConnectButtonEntityDescription(
        key="clear_bypass",
        translation_key="clear_bypass",
        press_fn=lambda location: location.clear_bypass(),
    ),
    TotalConnectButtonEntityDescription(
        key="bypass_all",
        translation_key="bypass_all",
        press_fn=lambda location: location.zone_bypass_all(),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: TotalConnectConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up a Total Connect button entity based on a config entry."""
    coordinator = config_entry.runtime_data
    entities: list[TotalConnectButtonEntity | TotalConnectZoneButtonEntity] = []

    for location in coordinator.client.locations.values():
        entities.extend(
            TotalConnectButtonEntity(
                coordinator=coordinator,
                location=location,
                entity_description=description,
            )
            for description in BUTTONS
        )
        for zone in location.zones.values():
            _LOGGER.debug(
                "Found new zone\n- name: %s\n- location_id: %s\n- partition_id: %s\n- zone_id: %s",
                zone.description,
                location.location_id,
                zone.partition,
                zone.zoneid,
            )
            if zone.can_be_bypassed:
                entities.append(
                    TotalConnectZoneButtonEntity(
                        coordinator=coordinator,
                        config_entry=config_entry,
                        location=location,
                        zone=zone,
                        entity_description=TotalConnectButtonEntityDescription(
                            key="bypass",
                            translation_key="bypass",
                            press_fn=lambda zone: zone.bypass(),
                        ),
                    )
                )

    async_add_entities(entities)


class TotalConnectButtonEntity(TotalConnectLocationEntity, ButtonEntity):
    """Representation of a Total Connect button entity."""

    entity_description: TotalConnectButtonEntityDescription

    def __init__(
        self,
        coordinator: TotalConnectDataUpdateCoordinator,
        location: TotalConnectLocation,
        entity_description: TotalConnectButtonEntityDescription,
    ) -> None:
        """Initialize the Total Connect button entity."""
        super().__init__(coordinator, location)
        self.entity_description = entity_description
        self._attr_unique_id = f"{location.location_id}_{entity_description.key}"

    @override
    def press(self) -> None:
        """Press the button."""
        self.entity_description.press_fn(self._location)


class TotalConnectZoneButtonEntity(TotalConnectZoneEntity, ButtonEntity):
    """Representation of a Total Connect button entity."""

    entity_description: TotalConnectButtonEntityDescription

    def __init__(
        self,
        coordinator: TotalConnectDataUpdateCoordinator,
        config_entry: TotalConnectConfigEntry,
        location: TotalConnectLocation,
        zone: TotalConnectZone,
        entity_description: TotalConnectButtonEntityDescription,
    ) -> None:
        """Initialize the Total Connect button entity."""
        super().__init__(
            coordinator, config_entry, location, zone, entity_description.key
        )
        self.entity_description = entity_description

    @override
    def press(self) -> None:
        """Press the button."""
        self.entity_description.press_fn(self._zone)
