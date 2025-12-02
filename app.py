from datetime import datetime
from typing import Optional

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
)
from werkzeug.middleware.proxy_fix import ProxyFix

from config import Config
from database import db
from models import Property, ScoringConfig
from forms import PropertyInputForm, PropertyEditForm, WeightsForm
from parsing import parse_property_text
from scoring import recompute_all_scores


app = Flask(__name__)
app.config.from_object(Config)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

db.init_app(app)


@app.before_first_request
def init_database() -> None:
    """Create tables and make sure we have at least one ScoringConfig row."""
    db.create_all()
    ScoringConfig.get_singleton()
    # Ensure existing scores are computed at startup
    recompute_all_scores()


@app.route("/", methods=["GET", "POST"])
def index():
    """
    Home page: paste property text + optional source.
    On submit: parse, create Property, recompute scores, redirect to detail page.
    """
    form = PropertyInputForm()
    if form.validate_on_submit():
        parsed = parse_property_text(form.raw_text.data)
        prop = Property(
            raw_text=form.raw_text.data,
            source=form.source.data.strip() or None,
            created_at=datetime.utcnow(),
            price=parsed.get("price"),
            price_raw=parsed.get("price_raw"),
            currency=parsed.get("currency"),
            area_m2=parsed.get("area_m2"),
            area_raw=parsed.get("area_raw"),
            bedrooms=parsed.get("bedrooms"),
            bathrooms=parsed.get("bathrooms"),
            parking=parsed.get("parking"),
            furnished=parsed.get("furnished"),
            location_text=parsed.get("location_text"),
            floor=parsed.get("floor"),
            property_type=parsed.get("property_type"),
        )
        db.session.add(prop)
        db.session.commit()

        # Recompute scores with the new property included
        recompute_all_scores()

        flash("Property entry created and parsed.", "success")
        return redirect(url_for("property_detail", property_id=prop.id))

    return render_template("index.html", form=form)


@app.route("/properties")
def properties():
    """
    List all properties with simple filtering and sorting.
    Query params:
      - sort: id | price | area | price_per_m2 | score
      - min_price, max_price
      - min_bedrooms
    """
    sort = request.args.get("sort", "id")
    min_price = _to_float(request.args.get("min_price"))
    max_price = _to_float(request.args.get("max_price"))
    min_bedrooms = _to_int(request.args.get("min_bedrooms"))

    query = Property.query

    if min_price is not None:
        query = query.filter(Property.price.isnot(None), Property.price >= min_price)
    if max_price is not None:
        query = query.filter(Property.price.isnot(None), Property.price <= max_price)
    if min_bedrooms is not None:
        query = query.filter(Property.bedrooms.isnot(None), Property.bedrooms >= min_bedrooms)

    # Fetch all to allow derived field sorting (price_per_m2)
    properties_list = query.all()

    if sort == "price":
        properties_list.sort(key=lambda p: (p.price is None, p.price))
    elif sort == "area":
        properties_list.sort(key=lambda p: (p.area_m2 is None, p.area_m2))
    elif sort == "price_per_m2":
        properties_list.sort(key=lambda p: (p.price_per_m2 is None, p.price_per_m2))
    elif sort == "score":
        properties_list.sort(key=lambda p: (p.computed_score is None, p.computed_score), reverse=True)
    else:
        properties_list.sort(key=lambda p: p.id)

    return render_template(
        "entries.html",
        properties=properties_list,
        sort=sort,
        min_price=request.args.get("min_price", ""),
        max_price=request.args.get("max_price", ""),
        min_bedrooms=request.args.get("min_bedrooms", ""),
    )


@app.route("/properties/<int:property_id>", methods=["GET", "POST"])
def property_detail(property_id: int):
    """Show and edit a single property."""
    prop = Property.query.get_or_404(property_id)
    form = PropertyEditForm(obj=prop)

    if form.validate_on_submit():
        form.populate_obj(prop)
        db.session.commit()
        # Scores depend on relative stats, so recompute for all
        recompute_all_scores()
        flash("Property updated and scores recomputed.", "success")
        return redirect(url_for("property_detail", property_id=prop.id))

    return render_template("entry_detail.html", prop=prop, form=form)


@app.route("/weights", methods=["GET", "POST"])
def weights():
    """View and edit scoring weights."""
    config = ScoringConfig.get_singleton()
    form = WeightsForm(obj=config)

    if form.validate_on_submit():
        form.populate_obj(config)
        db.session.commit()
        recompute_all_scores()
        flash("Weights updated and scores recomputed for all properties.", "success")
        return redirect(url_for("weights"))

    return render_template("weights.html", form=form, config=config)


@app.route("/summary")
def summary():
    """Show aggregated statistics and top properties by score."""
    properties = Property.query.all()
    count = len(properties)

    price_values = [p.price for p in properties if p.price is not None]
    area_values = [p.area_m2 for p in properties if p.area_m2 is not None]
    ppm_values = [p.price_per_m2 for p in properties if p.price_per_m2 is not None]

    stats = {
        "count": count,
        "price_min": min(price_values) if price_values else None,
        "price_avg": sum(price_values) / len(price_values) if price_values else None,
        "price_max": max(price_values) if price_values else None,
        "area_min": min(area_values) if area_values else None,
        "area_avg": sum(area_values) / len(area_values) if area_values else None,
        "area_max": max(area_values) if area_values else None,
        "ppm_min": min(ppm_values) if ppm_values else None,
        "ppm_avg": sum(ppm_values) / len(ppm_values) if ppm_values else None,
        "ppm_max": max(ppm_values) if ppm_values else None,
    }

    top_properties = sorted(
        [p for p in properties if p.computed_score is not None],
        key=lambda p: p.computed_score,
        reverse=True,
    )[:5]

    return render_template("summary.html", stats=stats, top_properties=top_properties)


def _to_float(value: Optional[str]) -> Optional[float]:
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _to_int(value: Optional[str]) -> Optional[int]:
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


if __name__ == "__main__":
    # Direct run for convenience (development use)
    app.run(host="0.0.0.0", port=5000, debug=True)
