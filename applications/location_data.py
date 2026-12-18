import json
from functools import lru_cache
from pathlib import Path

from django.conf import settings


@lru_cache(maxsize=1)
def get_location_data():

    data_dir = Path(settings.BASE_DIR) / "static" / "data"

    with open(data_dir / "provinces.json", encoding="utf-8") as file:
        provinces = json.load(file)

    with open(data_dir / "cities-filtered.json", encoding="utf-8") as file:
        cities = json.load(file)

    cities_by_province = {}

    for city in cities:
        province_id = str(city["province_id"])

        cities_by_province.setdefault(
            province_id, []
        ).append(city["name"])

    province_id_by_name = {
        province["name"]: str(province["id"])
        for province in provinces
    }

    for province_id in cities_by_province:
        cities_by_province[province_id].sort()

    provinces.sort(key=lambda item: item["name"])

    return provinces, cities_by_province, province_id_by_name