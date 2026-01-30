from rest_framework import serializers


class LegSerializer(serializers.Serializer):
    origin = serializers.CharField(max_length=10)
    destination = serializers.CharField(max_length=10)
    date = serializers.CharField(max_length=20)


class FlightSearchSerializer(serializers.Serializer):
    legs = LegSerializer(many=True)
    ADT = serializers.CharField(default='1')
    CNN = serializers.CharField(default='0')
    INF = serializers.CharField(default='0')
    cabin = serializers.CharField(default='C')

    def validate_legs(self, value):
        if not value:
            raise serializers.ValidationError("At least one leg is required")
        if len(value) > 6:
            raise serializers.ValidationError("Maximum 6 legs allowed")
        return value


class FlightResultSerializer(serializers.Serializer):
    departure = serializers.CharField()
    arrival = serializers.CharField()
    date = serializers.CharField()
    price = serializers.DecimalField(max_digits=10, decimal_places=2)
    airline = serializers.CharField()
    trip_type = serializers.CharField()
    