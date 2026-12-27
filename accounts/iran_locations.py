import json
from functools import lru_cache
from pathlib import Path


DATA_DIR = Path(__file__).resolve().parent / "data"


@lru_cache(maxsize=1)
def _location_data():
    with (DATA_DIR / "provinces.json").open(encoding="utf-8") as file:
        provinces = json.load(file)
    with (DATA_DIR / "cities.json").open(encoding="utf-8") as file:
        cities = json.load(file)

    province_names = {province["fa"] for province in provinces}
    cities_by_province = {province: [] for province in province_names}
    for city in cities:
        cities_by_province[city["provinceFa"]].append(city["fa"])

    return provinces, cities_by_province


def province_choices():
    provinces, _ = _location_data()
    return [(province["fa"], province["fa"]) for province in provinces]


def cities_for_province(province):
    _, cities_by_province = _location_data()
    return cities_by_province.get(province, [])
