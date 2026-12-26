import json
from functools import lru_cache
from pathlib import Path

from django.conf import settings


def _data_path(filename):
    return Path(settings.BASE_DIR) / "static" / "data" / filename


@lru_cache(maxsize=1)
def get_provinces():
    with _data_path("provinces.json").open(encoding="utf-8") as file:
        provinces = json.load(file)
    return sorted(provinces, key=lambda item: item["name"])


@lru_cache(maxsize=1)
def get_all_cities():
    with _data_path("cities-filtered.json").open(encoding="utf-8") as file:
        return json.load(file)


@lru_cache(maxsize=64)
def get_cities_for_province(province_id):
    province_id = str(province_id)
    return sorted(
        [city["name"] for city in get_all_cities()
         if str(city["province_id"]) == province_id]
    )


def get_province_id_by_name(name):
    for province in get_provinces():
        if province["name"] == name:
            return str(province["id"])
    return None
