from models import db, Product, User
from werkzeug.security import generate_password_hash
def create_admin(app):
    with app.app_context():
        if not User.query.filter_by(username='admin').first():
            u = User(username='admin', password=generate_password_hash('admin123'), is_admin=True)
            db.session.add(u)
            db.session.commit()
        if Product.query.count() == 0:
            items = [
                {'name':'T-Shirt', 'description':'Comfort cotton t-shirt', 'price':499, 'stock':20},
                {'name':'Jeans', 'description':'Blue denim jeans', 'price':999, 'stock':15},
                {'name':'Sneakers', 'description':'Sporty sneakers', 'price':1499, 'stock':10},
                {'name':'Watch', 'description':'Stylish wrist watch', 'price':1199, 'stock':8},
            ]
            for it in items:
                p = Product(name=it['name'], description=it['description'], price=it['price'], stock=it['stock'])
                db.session.add(p)
            db.session.commit()
