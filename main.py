from dataframe import create_training_database, create_frontend_database, save_df, save_encoder, load_df, encode
from model import FashionPricePredictor, train_model, evaluate_model, save_model, load_data, preprocess_data, get_score

create_frontend_database(start_page=1, end_page=5, item_count=20)