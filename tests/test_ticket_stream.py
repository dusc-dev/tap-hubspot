"""Tests for TicketStream dynamic properties functionality."""

from unittest.mock import MagicMock, patch

import pytest

from tap_hubspot.client import DynamicIncrementalHubspotStream, HubspotStream
from tap_hubspot.streams import (
    ContactStream,
    DealStream,
    TicketStream,
)


class TestTicketStreamInheritance:
    """Test that TicketStream properly extends DynamicIncrementalHubspotStream."""

    def test_ticket_stream_extends_dynamic_incremental(self):
        """TicketStream should extend DynamicIncrementalHubspotStream for dynamic properties."""
        assert issubclass(TicketStream, DynamicIncrementalHubspotStream)

    def test_ticket_stream_not_base_hubspot_stream(self):
        """TicketStream should not directly extend HubspotStream (would have static schema)."""
        # It still extends HubspotStream indirectly through the chain, but the direct parent
        # should be DynamicIncrementalHubspotStream
        assert TicketStream.__bases__[0] is DynamicIncrementalHubspotStream

    def test_ticket_stream_same_base_as_deals(self):
        """TicketStream should have the same base class as DealStream."""
        assert TicketStream.__bases__ == DealStream.__bases__

    def test_ticket_stream_same_base_as_contacts(self):
        """TicketStream should have the same base class as ContactStream."""
        assert TicketStream.__bases__ == ContactStream.__bases__


class TestTicketStreamAttributes:
    """Test TicketStream has correct stream configuration attributes."""

    def test_stream_name(self):
        """TicketStream should have name 'tickets'."""
        assert TicketStream.name == "tickets"

    def test_stream_path(self):
        """TicketStream should have correct API path."""
        assert TicketStream.path == "/objects/tickets"

    def test_incremental_path(self):
        """TicketStream should have incremental search path for pagination."""
        assert TicketStream.incremental_path == "/objects/tickets/search"

    def test_primary_keys(self):
        """TicketStream should use 'id' as primary key."""
        assert TicketStream.primary_keys == ("id",)

    def test_replication_key(self):
        """TicketStream should use hs_lastmodifieddate for incremental replication."""
        assert TicketStream.replication_key == "hs_lastmodifieddate"

    def test_replication_method(self):
        """TicketStream should use INCREMENTAL replication method."""
        assert TicketStream.replication_method == "INCREMENTAL"

    def test_records_jsonpath(self):
        """TicketStream should parse results from correct JSON path."""
        assert TicketStream.records_jsonpath == "$[results][*]"


class TestTicketStreamDynamicSchema:
    """Test that TicketStream dynamically generates schema from HubSpot properties API."""

    @pytest.fixture
    def mock_tap(self):
        """Create a mock tap instance."""
        tap = MagicMock()
        tap.config = {"access_token": "test_token"}
        tap.state = {}
        return tap

    @pytest.fixture
    def mock_properties(self):
        """Sample HubSpot ticket properties returned from the properties API."""
        return [
            {"name": "createdate", "type": "datetime"},
            {"name": "hs_lastmodifieddate", "type": "datetime"},
            {"name": "hs_pipeline", "type": "string"},
            {"name": "hs_pipeline_stage", "type": "string"},
            {"name": "hs_ticket_priority", "type": "enumeration"},
            {"name": "hubspot_owner_id", "type": "string"},
            {"name": "subject", "type": "string"},
            {"name": "content", "type": "string"},
            {"name": "hs_ticket_category", "type": "enumeration"},
            {"name": "hs_object_id", "type": "number"},
            {"name": "custom_property_1", "type": "string"},
            {"name": "custom_property_2", "type": "number"},
        ]

    def test_schema_includes_standard_fields(self, mock_tap, mock_properties):
        """Schema should include standard HubSpot CRM fields."""
        with patch.object(
            DynamicIncrementalHubspotStream,
            "hs_properties",
            new_callable=lambda: property(
                lambda self: {p["name"]: p["type"] for p in mock_properties}
            ),
        ):
            stream = TicketStream(mock_tap)
            schema = stream.schema

            # Check standard fields exist
            assert "id" in schema["properties"]
            assert "properties" in schema["properties"]
            assert "createdAt" in schema["properties"]
            assert "updatedAt" in schema["properties"]
            assert "archived" in schema["properties"]

    def test_schema_includes_replication_key(self, mock_tap, mock_properties):
        """Schema should include the replication key field at top level."""
        with patch.object(
            DynamicIncrementalHubspotStream,
            "hs_properties",
            new_callable=lambda: property(
                lambda self: {p["name"]: p["type"] for p in mock_properties}
            ),
        ):
            stream = TicketStream(mock_tap)
            schema = stream.schema

            # Replication key should be at top level for incremental sync
            assert "hs_lastmodifieddate" in schema["properties"]

    def test_dynamic_properties_in_schema(self, mock_tap, mock_properties):
        """All properties from HubSpot API should be included in schema."""
        with patch.object(
            DynamicIncrementalHubspotStream,
            "hs_properties",
            new_callable=lambda: property(
                lambda self: {p["name"]: p["type"] for p in mock_properties}
            ),
        ):
            stream = TicketStream(mock_tap)
            schema = stream.schema

            # Properties should be nested under 'properties' object
            properties_schema = schema["properties"]["properties"]["properties"]

            # Check all mock properties are in schema
            for prop in mock_properties:
                assert prop["name"] in properties_schema, (
                    f"Property {prop['name']} should be in schema"
                )

    def test_custom_properties_in_schema(self, mock_tap, mock_properties):
        """Custom HubSpot properties should also be included in schema."""
        with patch.object(
            DynamicIncrementalHubspotStream,
            "hs_properties",
            new_callable=lambda: property(
                lambda self: {p["name"]: p["type"] for p in mock_properties}
            ),
        ):
            stream = TicketStream(mock_tap)
            schema = stream.schema

            properties_schema = schema["properties"]["properties"]["properties"]

            # Custom properties should be dynamically included
            assert "custom_property_1" in properties_schema
            assert "custom_property_2" in properties_schema


class TestTicketStreamUrlBase:
    """Test TicketStream URL configuration."""

    @pytest.fixture
    def mock_tap(self):
        """Create a mock tap instance."""
        tap = MagicMock()
        tap.config = {"access_token": "test_token"}
        tap.state = {}
        return tap

    def test_url_base(self, mock_tap):
        """TicketStream should use CRM v3 API."""
        with patch.object(
            DynamicIncrementalHubspotStream,
            "hs_properties",
            new_callable=lambda: property(lambda self: {}),
        ):
            stream = TicketStream(mock_tap)
            assert stream.url_base == "https://api.hubapi.com/crm/v3"


class TestTicketStreamConsistency:
    """Test that TicketStream is consistent with other dynamic streams."""

    def test_has_same_attributes_as_deal_stream(self):
        """TicketStream should have same attribute pattern as DealStream."""
        ticket_attrs = {"name", "path", "incremental_path", "primary_keys",
                       "replication_key", "replication_method", "records_jsonpath"}
        deal_attrs = {"name", "path", "incremental_path", "primary_keys",
                     "replication_key", "replication_method", "records_jsonpath"}

        for attr in ticket_attrs:
            assert hasattr(TicketStream, attr), f"TicketStream missing {attr}"

        for attr in deal_attrs:
            assert hasattr(DealStream, attr), f"DealStream missing {attr}"

    def test_no_hardcoded_schema(self):
        """TicketStream should not have a hardcoded schema attribute."""
        # DynamicIncrementalHubspotStream uses @cached_property for schema
        # so 'schema' should not be in __dict__ of the class itself
        assert "schema" not in TicketStream.__dict__, (
            "TicketStream should not have hardcoded schema - "
            "it should inherit dynamic schema from DynamicIncrementalHubspotStream"
        )
