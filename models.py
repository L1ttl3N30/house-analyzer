from datetime import datetime
from typing import Optional

from database import db


class Property(db.Model):
    __tablename__ = "properties"

    id = db.Column(db.Integer, primary_key=True)
    raw_text = db.Column(db.Text, nullable=False)
    source = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    # Parsed / normalized fields
    price = db.Column(db.Float, nullable=True)
    price_raw = db.Column(db.String(64), nullable=True)
    currency = db.Column(db.String(10), nullable=True)

    area_m2 = db.Column(db.Float, nullable=True)
    area_raw = db.Column(db.String(64), nullable=True)

    bedrooms = db.Column(db.Integer, nullable=True)
    bathrooms = db.Column(db.Integer, nullable=True)

    parking = db.Column(db.String(32), nullable=True)
    furnished = db.Column(db.String(32), nullable=True)

    location_text = db.Column(db.String(255), nullable=True)
    floor = db.Column(db.String(32), nullable=True)
    property_type = db.Column(db.String(50), nullable=True)

    notes = db.Column(db.Text, nullable=True)

    # User grading fields
    rating_location = db.Column(db.Float, nullable=True)
    rating_condition = db.Column(db.Float, nullable=True)
    rating_value_for_money = db.Column(db.Float, nullable=True)
    rating_noise = db.Column(db.Float, nullable=True)
    overall_manual_rating = db.Column(db.Float, nullable=True)

    # Computed score (based on current ScoringConfig)
    computed_score = db.Column(db.Float, nullable=True)

    @property
    def price_per_m2(self) -> Optional[float]:
        if self.price is not None and self.area_m2 not in (None, 0):
            return self.price / self.area_m2
        return None

    def __repr__(self) -> str:
        return f"<Property id={self.id} price={self.price} area={self.area_m2}>"


class ScoringConfig(db.Model):
    """
    Single-row table storing global scoring weights & options.
    """

    __tablename__ = "scoring_config"

    id = db.Column(db.Integer, primary_key=True)

    # Feature weights
    w_price_per_m2 = db.Column(db.Float, nullable=False, default=1.0)
    w_bedrooms = db.Column(db.Float, nullable=False, default=0.5)
    w_bathrooms = db.Column(db.Float, nullable=False, default=0.5)
    w_rating_location = db.Column(db.Float, nullable=False, default=1.0)
    w_rating_condition = db.Column(db.Float, nullable=False, default=1.0)
    w_rating_value_for_money = db.Column(db.Float, nullable=False, default=1.0)
    w_rating_noise = db.Column(db.Float, nullable=False, default=0.5)
    w_manual_rating = db.Column(db.Float, nullable=False, default=1.0)

    # Normalization options
    lower_price_per_m2_better = db.Column(db.Boolean, nullable=False, default=True)
    lower_noise_better = db.Column(db.Boolean, nullable=False, default=True)

    @classmethod
    def get_singleton(cls) -> "ScoringConfig":
        config = cls.query.first()
        if config is None:
            config = cls()
            db.session.add(config)
            db.session.commit()
        return config

    def __repr__(self) -> str:
        return f"<ScoringConfig id={self.id}>"
