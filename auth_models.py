from flask_sqlalchemy import SQLAlchemy

# create db object for models
db = SQLAlchemy()

# database model for storing user login details
class User(db.Model):

    # unique id for each user
    id = db.Column(db.Integer, primary_key=True)

    # email field (must be unique)
    email = db.Column(db.String(150), unique=True, nullable=False)

    # hashed password
    password = db.Column(db.String(200), nullable=False)