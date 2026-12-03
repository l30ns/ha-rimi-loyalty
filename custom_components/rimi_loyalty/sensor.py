"""Sensors for Rimi Loyalty."""

from __future__ import annotations

from datetime import datetime, timezone

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_LEGAL_ENTITY, COUNTRY_BY_LEGAL_ENTITY, DOMAIN
from .coordinator import RimiCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: RimiCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            RimiBalanceSensor(coordinator, entry),
            RimiSavingsSensor(coordinator, entry),
            RimiCardholderSensor(coordinator, entry),
        ]
    )


class _RimiBase(CoordinatorEntity[RimiCoordinator], SensorEntity):
    """Shared device + naming for Rimi sensors."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: RimiCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._entry = entry
        legal_entity = entry.data[CONF_LEGAL_ENTITY]
        country = COUNTRY_BY_LEGAL_ENTITY.get(legal_entity, legal_entity)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"Rimi Loyalty ({country})",
            manufacturer="l30ns",
            model="Mans Rimi nauda (unofficial integration)",
            sw_version=getattr(coordinator, "integration_version", None),
            configuration_url="https://github.com/l30ns/ha-rimi-loyalty",
        )


class RimiBalanceSensor(_RimiBase):
    """The spendable loyalty balance ('Mans Rimi nauda')."""

    _attr_translation_key = "balance"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_state_class = SensorStateClass.TOTAL
    _attr_icon = "mdi:cash"

    def __init__(self, coordinator: RimiCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_balance"

    @property
    def native_value(self) -> float | None:
        return self.coordinator.data.get("balance")

    @property
    def native_unit_of_measurement(self) -> str | None:
        return self.coordinator.data.get("currency", "EUR")

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        data = self.coordinator.data
        expired_date = data.get("expired_date")
        iso = None
        if expired_date:
            iso = datetime.fromtimestamp(expired_date, tz=timezone.utc).isoformat()
        return {
            "month_earning": data.get("month_earning"),
            "expiring_balance": data.get("expired_balance"),
            "expiring_date": iso,
            "reward_points": data.get("reward_points"),
            "legal_entity": data.get("legal_entity"),
        }


class RimiCardholderSensor(_RimiBase):
    """The name on the loyalty card."""

    _attr_translation_key = "cardholder"
    _attr_icon = "mdi:account"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: RimiCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_cardholder"

    @property
    def native_value(self) -> str | None:
        return self.coordinator.data.get("cardholder")

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        return {"card_number": self.coordinator.data.get("card_number")}


class RimiSavingsSensor(_RimiBase):
    """Total savings/discount earned ('Ietaupījums')."""

    _attr_translation_key = "savings"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_state_class = SensorStateClass.TOTAL
    _attr_icon = "mdi:sale"
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator: RimiCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_savings"

    @property
    def native_value(self) -> float | None:
        return self.coordinator.data.get("discount")

    @property
    def native_unit_of_measurement(self) -> str | None:
        return self.coordinator.data.get("currency", "EUR")
