from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from werkzeug.security import generate_password_hash, check_password_hash
import os
from auth_models import db, User
import pandas as pd
import ast

# create flask app
app = Flask(__name__, template_folder='templates', static_folder='static')

# secret key for flash messages
app.secret_key = "Hitastrikelikejudebellingham"

# enable basic session storage
app.config["SESSION_PERMANENT"] = False


# absolute path to project folder
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# absolute path to database folder
DB_DIR = os.path.join(BASE_DIR, "database")

# make sure folder exists
os.makedirs(DB_DIR, exist_ok=True)

# full path to users.db
db_path = os.path.join(DB_DIR, "users.db")

app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{db_path}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# initialise database with this app
db.init_app(app)

frontend_csv_path = os.path.join(BASE_DIR, "database/frontend_data.csv")
df = pd.read_csv(frontend_csv_path)

def parse_list(value):
    try:
        return ast.literal_eval(value)
    except:
        return []
    
def get_item_type(category_str: str) -> str:
    """
    Convert a category list string into a simplified item type
    (e.g., 'hoodie', 'trousers', 'shirt').
    """
    cats = parse_list(category_str)         # Convert stored category data into a Python list
    text = " ".join(cats).lower()           # Combine categories into one lowercase string for matching

    # Mapping of possible keywords → simplified item type
    mapping = [
        ("hoodie", "hoodie"),
        ("hoodies", "hoodie"),
        ("sweatshirt", "hoodie"),
        ("sweatshirts", "hoodie"),
        ("joggers", "trousers"),
        ("trousers", "trousers"),
        ("jeans", "trousers"),
        ("shorts", "shorts"),
        ("t-shirt", "t-shirt"),
        ("t shirts", "t-shirt"),
        ("shirt", "shirt"),
        ("shirts", "shirt"),
        ("jacket", "jacket"),
        ("coat", "coat"),
        ("hooded", "hoodie"),
        ("hat", "hat"),
        ("caps", "hat"),
    ]

    # Return the first matching simplified type
    for keyword, item_type in mapping:
        if keyword in text:
            return item_type

    # Fallback: use the last category or 'other' if empty
    return cats[-1].lower() if cats else "other"


def detect_source(url):
    url_lower = str(url).lower()    # Normalize URL for comparison

    # Identify platform based on domain
    if "vinted" in url_lower:
        return "Vinted"
    if "depop" in url_lower:
        return "Depop"
    if "ebay" in url_lower:
        return "eBay"

    return "Other"                  # Default if no platform matches


# Precompute extra columns at load time for efficiency
df["item_type"] = df["category"].apply(get_item_type)
df["source"] = df["url"].apply(detect_source)



@app.route("/product/<int:product_id>")
def product_page(product_id):

    # check if the product ID is valid
    if product_id < 0 or product_id >= len(df):
        abort(404)

    # get the product row from the dataframe
    row = df.iloc[product_id]

    # extract image links and categories (stored as strings)
    images = parse_list(row["image_links"])
    categories = parse_list(row["category"])

    # get the item name from the category list
    item_name = categories[-1] if len(categories) > 0 else "Item"

    # build the display title
    # (hide brand if it's "Source Unknown")
    if row["brand"] == "Source Unknown":
        title = item_name
    else:
        title = f"{row['brand']} {item_name}"

    # build the score colour from R, G, B columns
    score_colour = "#{:02x}{:02x}{:02x}".format(
        int(row["colour_r"]),
        int(row["colour_g"]),
        int(row["colour_b"])
    )

    price = str(row["price"])
    pence = price.split(".")[-1]
    if len(pence) == 1:
        price += "0"

    # package all product data for the template
    product = {
        "id": product_id,
        "url": row["url"],
        "brand": row["brand"],
        "size": row["size"],
        "condition": row["condition"],
        "price": price,
        "score": int(row["score"]),
        "categories": categories,
        "title": title,
        "image_main": images[0] if len(images) > 0 else "",
        "image_thumbs": images[:3],
        "score_colour": score_colour
    }

    # render the product page
    return render_template("product.html", product=product)

@app.route("/results")
def results_page():
    # Get query parameters from URL
    search_term = request.args.get("q", "").strip()
    type_filter = request.args.get("type", "").strip().lower()
    sort_by = request.args.get("sort", "score_desc")

    # Start with a copy of the full dataframe
    filtered = df.copy()
    filtered = filtered[filtered["image_links"].str.len() > 2]

    # Filter by search term in brand or category text (case-insensitive)
    if search_term:
        mask = (
            filtered["brand"].str.contains(search_term, case=False, na=False)
            | filtered["category"].str.contains(search_term, case=False, na=False)
        )
        filtered = filtered[mask]

    # Filter by item type (e.g. hoodie, trousers, shirt)
    if type_filter:
        filtered = filtered[filtered["item_type"] == type_filter]

    # Apply sorting based on user choice
    if sort_by == "price_asc":
        filtered = filtered.sort_values("price", ascending=True)
    elif sort_by == "price_desc":
        filtered = filtered.sort_values("price", ascending=False)
    else:  # default: best deal first using score
        filtered = filtered.sort_values("score", ascending=False)

    items = []

    # Build a list of item dictionaries for the template
    for idx, row in filtered.iterrows():
        images = parse_list(row["image_links"])
        cats = parse_list(row["category"])

        # Use last category as item name if available
        item_name = cats[-1] if len(cats) > 0 else "Item"

        # Build a title that hides "Source Unknown" brand
        if row["brand"] == "Source Unknown":
            title = item_name
        else:
            title = f"{row['brand']} {item_name}"

        # Colour for score badge from RGB columns
        score_colour = "#{:02x}{:02x}{:02x}".format(
            int(row["colour_r"]),
            int(row["colour_g"]),
            int(row["colour_b"])
        )

        # Ensure price always has two decimal places
        price = str(row["price"])
        pence = price.split(".")[-1]
        if len(pence) == 1:
            price += "0"

        # Append formatted item data to list
        items.append({
            "id": int(idx),
            "title": title,
            "brand": row["brand"],
            "size": row["size"],
            "condition": row["condition"],
            "price": price,
            "score": int(row["score"]),
            "item_type": row["item_type"],
            "source": row["source"],
            "image_main": images[0] if len(images) > 0 else "",
            "score_colour": score_colour,
        })

    # Unique item types for the filter dropdown
    item_types = sorted(df["item_type"].dropna().unique())

    # Render the results page with items and filter state
    return render_template(
        "results.html",
        items=items,
        item_types=item_types,
        current_type=type_filter,
        search_term=search_term,
        sort_by=sort_by,
    )

@app.route("/")
def home():
    # sort listings by score, highest first
    sorted_df = df.sort_values("score", ascending=False)

    recommended = []

    for idx, row in sorted_df.iterrows():
        # turn image_links string into a list
        images = parse_list(row["image_links"])
        # skip items that do not have any images
        if not images:
            continue

        # get item name from category list
        cats = parse_list(row["category"])
        item_name = cats[-1] if len(cats) > 0 else "Item"

        # build a display title
        if row["brand"] == "Source Unknown":
            title = item_name
        else:
            title = f"{row['brand']} {item_name}"

        # format price so it always has 2 decimal places
        price = str(row["price"])
        pence = price.split(".")[-1]
        if len(pence) == 1:
            price += "0"

        # add this item to the recommended list
        recommended.append({
            "id": int(idx),
            "title": title,
            "brand": row["brand"],
            "size": row["size"],
            "price": price,
            "image_main": images[0],   # first image as thumbnail
        })

        # only take the first 5 best deals
        if len(recommended) == 5:
            break

    # send recommended items to the home page template
    return render_template("home.html", recommended=recommended)




@app.route("/signup", methods=["GET", "POST"])
def signup():

    # if the user submitted the signup form
    if request.method == "POST":

        # get the form data
        email = request.form.get("email")
        password = request.form.get("password")

        # check if the email already exists
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash("Account already exists!")
            return redirect(url_for("signup"))

        # hash password before saving
        hashed_pw = generate_password_hash(password)

        # create new user
        new_user = User(email=email, password=hashed_pw)

        # save to database
        db.session.add(new_user)
        db.session.commit()

        # success message
        flash("Account created successfully!")
        return redirect(url_for("signup"))

    # show the signup page
    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():

    # if the user submitted the login form
    if request.method == "POST":

        # get login form data
        email = request.form.get("email")
        password = request.form.get("password")

        # check if the user exists
        user = User.query.filter_by(email=email).first()

        # if no user found
        if not user:
            flash("Email does not exist.")
            return redirect(url_for("login"))

        # check if password matches
        if not check_password_hash(user.password, password):
            flash("Incorrect password.")
            return redirect(url_for("login"))

        # store user ID in session
        session["user_id"] = user.id

        # successful login
        flash("Logged in successfully!")
        return redirect(url_for("home"))  # change if needed

    # show the login page
    return render_template("login.html")



if __name__ == "__main__":

    # create database tables if they do not exist
    with app.app_context():
        db.create_all()

    # run the app
    app.run(debug=True)
