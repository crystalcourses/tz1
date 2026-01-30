from django.db import models


class Flight(models.Model):
    TRIP_TYPES = [
        ('one-way', 'One Way'),
        ('return', 'Return'),
        ('multi-city', 'Multi City'),
    ]

    departure = models.CharField(max_length=10)
    arrival = models.CharField(max_length=10)
    date = models.DateTimeField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    airline = models.CharField(max_length=100)
    trip_type = models.CharField(max_length=20, choices=TRIP_TYPES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['departure', 'arrival', 'date']),
        ]

    def __str__(self):
        return f"{self.departure} -> {self.arrival} ({self.airline})"
