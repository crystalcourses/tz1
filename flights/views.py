from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny

from .serializers import FlightSearchSerializer
from .services import CacheService
from .scraper import FlightScraper


class FlightSearchView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = FlightSearchSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        search_params = serializer.validated_data
        
        cached_results = CacheService.get(search_params)
        if cached_results:
            return Response(cached_results, status=status.HTTP_200_OK)

        passengers = {
            'ADT': search_params['ADT'],
            'CNN': search_params['CNN'],
            'INF': search_params['INF'],
        }

        try:
            scraper = FlightScraper()
            results = scraper.search(
                legs=search_params['legs'],
                passengers=passengers,
                cabin=search_params['cabin']
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        CacheService.set(search_params, results)

        return Response(results, status=status.HTTP_200_OK)