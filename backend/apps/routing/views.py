from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.geospatial.models import City, Location
from apps.routing.models import RouteRecommendation
from apps.routing.engine import compute_route_recommendations


class RecommendRouteView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        origin_id = request.data.get("origin_id")
        dest_id = request.data.get("destination_id")
        criteria = request.data.get("criteria", "balanced")

        origin = Location.objects.select_related("city").filter(id=origin_id).first()
        dest = Location.objects.select_related("city").filter(id=dest_id).first()
        if not origin or not dest:
            return Response(
                {"message": "Valid origin_id and destination_id are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if origin.id == dest.id:
            return Response(
                {"message": "Origin and destination must be different locations."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        city = origin.city
        result = compute_route_recommendations(
            city=city, origin=origin, destination=dest, criteria=criteria
        )

        RouteRecommendation.objects.create(
            city=city,
            origin_location=origin,
            destination_location=dest,
            criteria=criteria,
            primary_route_json=result["primary_route"],
            alternative_routes_json=result["alternative_routes"],
            requested_by=request.user if request.user.is_authenticated else None,
        )
        return Response(result)
