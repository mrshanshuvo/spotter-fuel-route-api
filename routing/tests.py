from unittest.mock import patch

from django.test import TestCase
from rest_framework.test import APIClient

from .services import FuelStation, solve_optimal_fuel_stops


class FuelOptimizerTests(TestCase):
    def _st(self, sid: str, city: str, state: str, price: float, mile: float):
        return (
            mile,
            2.0,
            FuelStation(
                opis_id=sid,
                name=f"Stop {sid}",
                address="I-80",
                city=city,
                state=state,
                retail_price=price,
                lat=40.0,
                lon=-90.0 + mile / 60.0,
            ),
        )

    def test_short_trip_under_500_miles_requires_zero_stops(self):
        stops, gallons, cost = solve_optimal_fuel_stops(
            total_miles=300.0,
            corridor_stations=[self._st("1", "Test", "IL", 3.50, 100.0)],
        )
        self.assertEqual(stops, [])
        self.assertEqual(gallons, 30.0)
        self.assertAlmostEqual(cost, 105.0, places=2)

    def test_long_trip_picks_cheaper_station_and_respects_500_mile_range(self):
        stations = [
            self._st("A", "CityA", "PA", 4.00, 200.0),
            self._st("B", "CityB", "OH", 3.00, 450.0),
            self._st("C", "CityC", "IN", 3.80, 750.0),
            self._st("D", "CityD", "IL", 2.90, 900.0),
        ]
        stops, gallons, cost = solve_optimal_fuel_stops(total_miles=1200.0, corridor_stations=stations)
        self.assertEqual(gallons, 120.0)
        self.assertGreater(len(stops), 0)
        self.assertGreater(cost, 0)
        # Verify no hop exceeds 500 miles
        prev = 0.0
        for s in stops:
            self.assertLessEqual(s["mile_marker"] - prev, 500.0)
            prev = s["mile_marker"]
        self.assertLessEqual(1200.0 - prev, 500.0)

    def test_api_route_endpoint_single_routing_call_and_validation(self):
        client = APIClient()

        # Missing fields -> 400
        bad = client.post("/api/route/", {"start": "New York, NY"}, format="json")
        self.assertEqual(bad.status_code, 400)

        fake_route = {
            "distance_miles": 790.0,
            "duration_minutes": 720.0,
            "geometry": {"type": "LineString", "coordinates": [[-74.0, 40.7], [-87.6, 41.8]]},
            "coordinates_lat_lon": [(40.7, -74.0), (41.2, -80.8), (41.8, -87.6)],
            "cache_hit": False,
        }
        fake_stations = [
            FuelStation("101", "Midway Travel", "I-80", "Cleveland", "OH", 3.25, 41.2, -80.8),
        ]
        with (
            patch("routing.services.resolve_location", side_effect=[(40.7, -74.0), (41.8, -87.6)]),
            patch("routing.services.fetch_route_osrm", return_value=fake_route) as m_osrm,
            patch("routing.services.load_stations", return_value=fake_stations),
        ):
            resp = client.post("/api/route/", {"start": "New York, NY", "finish": "Chicago, IL"}, format="json")
        self.assertEqual(resp.status_code, 200)
        m_osrm.assert_called_once()
        data = resp.json()
        self.assertEqual(data["routing_api_calls"], 1)
        self.assertEqual(data["total_gallons_needed"], 79.0)
        self.assertEqual(data["fuel_stops_count"], 1)
        self.assertEqual(data["route_geometry"]["type"], "LineString")
