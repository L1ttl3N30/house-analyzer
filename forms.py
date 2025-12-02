from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    TextAreaField,
    FloatField,
    IntegerField,
    SelectField,
    SubmitField,
)
from wtforms.validators import DataRequired, Optional, NumberRange, Length


class PropertyInputForm(FlaskForm):
    raw_text = TextAreaField(
        "Property text",
        validators=[DataRequired(message="Please paste the property text.")],
    )
    source = StringField("Source (optional)", validators=[Length(max=255)])
    submit = SubmitField("Add Property")


class PropertyEditForm(FlaskForm):
    # Parsed fields
    price = FloatField("Price", validators=[Optional()])
    price_raw = StringField("Original price text", validators=[Optional(), Length(max=64)])
    currency = StringField("Currency", validators=[Optional(), Length(max=10)])

    area_m2 = FloatField("Area (m²)", validators=[Optional()])
    area_raw = StringField("Original area text", validators=[Optional(), Length(max=64)])

    bedrooms = IntegerField("Bedrooms", validators=[Optional(), NumberRange(min=0)])
    bathrooms = IntegerField("Bathrooms", validators=[Optional(), NumberRange(min=0)])

    parking = SelectField(
        "Parking",
        choices=[
            ("", "Unknown"),
            ("none", "None"),
            ("garage", "Garage"),
            ("street", "Street"),
            ("other", "Other"),
        ],
        validators=[Optional()],
    )
    furnished = SelectField(
        "Furnished",
        choices=[
            ("", "Unknown"),
            ("yes", "Furnished"),
            ("no", "Unfurnished"),
            ("partial", "Partially furnished"),
        ],
        validators=[Optional()],
    )

    location_text = StringField("Location", validators=[Optional(), Length(max=255)])
    floor = StringField("Floor", validators=[Optional(), Length(max=32)])

    property_type = SelectField(
        "Property type",
        choices=[
            ("", "Unknown"),
            ("apartment", "Apartment"),
            ("house", "House"),
            ("room", "Room"),
            ("studio", "Studio"),
            ("other", "Other"),
        ],
        validators=[Optional()],
    )

    notes = TextAreaField("Notes", validators=[Optional()])

    # Ratings 0–10
    rating_location = FloatField(
        "Rating: Location (0–10)",
        validators=[Optional(), NumberRange(min=0, max=10)],
    )
    rating_condition = FloatField(
        "Rating: Condition (0–10)",
        validators=[Optional(), NumberRange(min=0, max=10)],
    )
    rating_value_for_money = FloatField(
        "Rating: Value for money (0–10)",
        validators=[Optional(), NumberRange(min=0, max=10)],
    )
    rating_noise = FloatField(
        "Rating: Noise (0–10; lower is better)",
        validators=[Optional(), NumberRange(min=0, max=10)],
    )
    overall_manual_rating = FloatField(
        "Overall manual rating (0–10)",
        validators=[Optional(), NumberRange(min=0, max=10)],
    )

    submit = SubmitField("Save changes")


class WeightsForm(FlaskForm):
    w_price_per_m2 = FloatField("Weight: price per m²", validators=[DataRequired()])
    w_bedrooms = FloatField("Weight: bedrooms", validators=[DataRequired()])
    w_bathrooms = FloatField("Weight: bathrooms", validators=[DataRequired()])
    w_rating_location = FloatField("Weight: location rating", validators=[DataRequired()])
    w_rating_condition = FloatField("Weight: condition rating", validators=[DataRequired()])
    w_rating_value_for_money = FloatField("Weight: value-for-money rating", validators=[DataRequired()])
    w_rating_noise = FloatField("Weight: noise rating", validators=[DataRequired()])
    w_manual_rating = FloatField("Weight: manual overall rating", validators=[DataRequired()])

    lower_price_per_m2_better = SelectField(
        "Lower price per m² is better?",
        choices=[("true", "Yes"), ("false", "No")],
        validators=[DataRequired()],
    )
    lower_noise_better = SelectField(
        "Lower noise rating is better?",
        choices=[("true", "Yes"), ("false", "No")],
        validators=[DataRequired()],
    )

    submit = SubmitField("Save weights")

    def populate_obj(self, obj):
        super().populate_obj(obj)
        obj.lower_price_per_m2_better = self.lower_price_per_m2_better.data == "true"
        obj.lower_noise_better = self.lower_noise_better.data == "true"
    