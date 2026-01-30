import hashlib
import json
from django.core.cache import cache
from django.conf import settings


class CacheService:
    
    @staticmethod
    def generate_key(search_params):
        params_string = json.dumps(search_params, sort_keys=True)
        hash_value = hashlib.md5(params_string.encode()).hexdigest()
        return f"flight_search:{hash_value}"

    @staticmethod
    def get(search_params):
        key = CacheService.generate_key(search_params)
        return cache.get(key)

    @staticmethod
    def set(search_params, results):
        key = CacheService.generate_key(search_params)
        ttl = getattr(settings, 'CACHE_TTL', 3600)
        cache.set(key, results, ttl)
