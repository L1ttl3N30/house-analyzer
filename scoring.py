from typing import Dict, List, Optional

from database import db
from models import Property, ScoringConfig


def compute_normalization_stats(properties: List[Property]) -> Dict[str, Dict[str, float]]:
    """
    Compute min/max for each feature across all properties.
    Features:
      - price_per_m2
      - bedrooms
      - bathrooms
      - rating_location
      - rating_condition
      - rating_value_for_money
      - rating_noise
      - overall_manual_rating
    """
    feature_values: Dict[str, List[float]] = {
        "price_per_m2": [],
        "bedrooms": [],
        "bathrooms": [],
        "rating_location": [],
        "rating_condition": [],
        "rating_value_for_money": [],
        "rating_noise": [],
        "overall_manual_rating": [],
    }

    for p in properties:
        if p.price_per_m2 is not None:
            feature_values["price_per_m2"].append(p.price_per_m2)
        if p.bedrooms is not None:
            feature_values["bedrooms"].append(float(p.bedrooms))
        if p.bathrooms is not None:
            feature_values["bathrooms"].append(float(p.bathrooms))
        if p.rating_location is not None:
            feature_values["rating_location"].append(p.rating_location)
        if p.rating_condition is not None:
            feature_values["rating_condition"].append(p.rating_condition)
        if p.rating_value_for_money is not None:
            feature_values["rating_value_for_money"].append(p.rating_value_for_money)
        if p.rating_noise is not None:
            feature_values["rating_noise"].append(p.rating_noise)
        if p.overall_manual_rating is not None:
            feature_values["overall_manual_rating"].append(p.overall_manual_rating)

    stats: Dict[str, Dict[str, float]] = {}
    for name, values in feature_values.items():
        if not values:
            stats[name] = {"min": 0.0, "max": 0.0}
        else:
            stats[name] = {"min": min(values), "max": max(values)}

    return stats


def _normalize(
    value: Optional[float],
    feature_name: str,
    stats: Dict[str, Dict[str, float]],
    invert: bool = False,
) -> float:
    if value is None:
        return 0.5
    feature_stats = stats.get(feature_name)
    if not feature_stats:
        return 0.5
    min_v = feature_stats["min"]
    max_v = feature_stats["max"]
    if max_v == min_v:
        return 0.5
    norm = (value - min_v) / (max_v - min_v)
    if invert:
        norm = 1.0 - norm
    # Clamp to [0, 1]
    if norm < 0.0:
        norm = 0.0
    if norm > 1.0:
        norm = 1.0
    return norm


def compute_property_score(
    prop: Property,
    config: ScoringConfig,
    stats: Dict[str, Dict[str, float]],
) -> float:
    """
    Compute a weighted score in [0, 1] based on current config.
    """
    # Derived features
    price_per_m2 = prop.price_per_m2
    bedrooms = float(prop.bedrooms) if prop.bedrooms is not None else None
    bathrooms = float(prop.bathrooms) if prop.bathrooms is not None else None

    n_price_per_m2 = _normalize(
        price_per_m2, "price_per_m2", stats, invert=config.lower_price_per_m2_better
    )
    n_bedrooms = _normalize(bedrooms, "bedrooms", stats)
    n_bathrooms = _normalize(bathrooms, "bathrooms", stats)
    n_loc = _normalize(prop.rating_location, "rating_location", stats)
    n_cond = _normalize(prop.rating_condition, "rating_condition", stats)
    n_vfm = _normalize(prop.rating_value_for_money, "rating_value_for_money", stats)
    n_noise = _normalize(
        prop.rating_noise, "rating_noise", stats, invert=config.lower_noise_better
    )
    n_manual = _normalize(
        prop.overall_manual_rating, "overall_manual_rating", stats
    )

    weights = {
        "price_per_m2": config.w_price_per_m2,
        "bedrooms": config.w_bedrooms,
        "bathrooms": config.w_bathrooms,
        "loc": config.w_rating_location,
        "cond": config.w_rating_condition,
        "vfm": config.w_rating_value_for_money,
        "noise": config.w_rating_noise,
        "manual": config.w_manual_rating,
    }

    weighted_sum = (
        n_price_per_m2 * weights["price_per_m2"]
        + n_bedrooms * weights["bedrooms"]
        + n_bathrooms * weights["bathrooms"]
        + n_loc * weights["loc"]
        + n_cond * weights["cond"]
        + n_vfm * weights["vfm"]
        + n_noise * weights["noise"]
        + n_manual * weights["manual"]
    )
    total_weight = sum(weights.values()) or 1.0
    score = weighted_sum / total_weight
    return float(score)


def recompute_all_scores() -> None:
    """
    Recompute computed_score for all properties based on current config.
    """
    properties = Property.query.all()
    if not properties:
        return
    config = ScoringConfig.get_singleton()
    stats = compute_normalization_stats(properties)

    for p in properties:
        p.computed_score = compute_property_score(p, config, stats)

    db.session.commit()
