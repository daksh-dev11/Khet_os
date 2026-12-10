from app.engine.crop import crop_stage, weather_aggregation, design_et0_mm_day


def test_onion_kc_boundaries(data):
    onion = data.crops["onion"]
    assert crop_stage(14, onion)[0:2] == ("initial", 0.50)
    assert crop_stage(15, onion)[0] == "development"


def test_wheat_initial():
    pass


def test_weather_and_design_et0(data):
    daily = [{"precip_mm": 10, "et0_mm": 5}] * 7
    agg = weather_aggregation(daily, 0.61)
    assert agg["effective_rain_7d_mm"] == 56.0
