from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import RouteRequestSerializer
from .services import RoutePlanningError, get_station_count, plan_optimal_fuel_route


class HealthView(APIView):
    def get(self, request):
        return Response(
            {
                "status": "ok",
                "stations_loaded": get_station_count(),
            }
        )


class OptimalRouteView(APIView):
    """Return a USA driving route, map GeoJSON, optimal fuel stops, and total fuel cost.

    Supports both POST (JSON body: {"start": "...", "finish": "..."})
    and GET (?start=...&finish=...) for convenient Postman testing.
    """

    def post(self, request):
        return self._handle(request.data)

    def get(self, request):
        return self._handle(request.query_params)

    def _handle(self, raw_data):
        ser = RouteRequestSerializer(data=raw_data)
        if not ser.is_valid():
            return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)

        start = ser.validated_data["start"].strip()
        finish = ser.validated_data["finish"].strip()
        try:
            result = plan_optimal_fuel_route(start, finish)
        except RoutePlanningError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            return Response(
                {"error": f"Unable to compute route: {exc}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        return Response(result, status=status.HTTP_200_OK)
