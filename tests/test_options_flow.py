"""Tests for the OpenRouteService options flow."""
import pytest

from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.openrouteservice.const import (
    CONF_GEOCODING_CACHE_DAYS,
    CONF_LANGUAGE,
    CONF_ROUTE_CACHE_DAYS,
    CONF_UNITS,
    DOMAIN,
)

pytestmark = pytest.mark.usefixtures("enable_custom_integrations", "mock_ors_client")

SAVED_OPTIONS = {
    CONF_GEOCODING_CACHE_DAYS: 90,
    CONF_ROUTE_CACHE_DAYS: 30,
    CONF_UNITS: "km",
    CONF_LANGUAGE: "en",
}


@pytest.fixture
async def entry(hass: HomeAssistant) -> MockConfigEntry:
    """Set up a config entry with saved options."""
    config_entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_API_KEY: "test_api_key"},
        options=SAVED_OPTIONS,
    )
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    return config_entry


async def test_form_shows_saved_options(hass: HomeAssistant, entry: MockConfigEntry):
    """Test that the form opens with the saved options as defaults."""
    result = await hass.config_entries.options.async_init(entry.entry_id)

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"
    assert result["data_schema"]({}) == SAVED_OPTIONS


async def test_save_options(hass: HomeAssistant, entry: MockConfigEntry):
    """Test that changed options are saved and applied to the running entry."""
    new_options = {
        CONF_GEOCODING_CACHE_DAYS: 10,
        CONF_ROUTE_CACHE_DAYS: 5,
        CONF_UNITS: "mi",
        CONF_LANGUAGE: "pt",
    }
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], user_input=new_options
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == new_options

    entry_data = hass.data[DOMAIN][entry.entry_id]
    assert entry_data["geocoding_cache"].ttl_days == 10
    assert entry_data["route_cache"].ttl_days == 5
    assert entry_data["units"] == "mi"
    assert entry_data["language"] == "pt"


async def test_custom_language(hass: HomeAssistant, entry: MockConfigEntry):
    """Test that choosing a custom language asks for its code and saves it."""
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], user_input={**SAVED_OPTIONS, CONF_LANGUAGE: "custom"}
    )

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "custom_language"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], user_input={"custom_language_code": "sv"}
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {**SAVED_OPTIONS, CONF_LANGUAGE: "sv"}
