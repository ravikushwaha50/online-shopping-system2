from flask import Flask, render_template, request, redirect, url_for, flash, session
from config import Config
from models import db, Product, User, Order, OrderItem
from forms import ProductForm, AdminLoginForm, CheckoutForm, RegisterForm, LoginForm
from seed_data import create_admin
from werkzeug.security import generate_password_hash, check_password_hash
app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)
# Create DB and seed
with app.app_context():
    db.create_all()
    create_admin(app)
# ---------------- Public Routes ----------------
@app.route('/')
def index():
    products = Product.query.limit(8).all()
    return render_template('index.html', products=products)
@app.route('/products')
def products_list():
    products = Product.query.all()
    return render_template('products.html', products=products)
@app.route('/product/<int:pid>')
def product_detail(pid):
    p = Product.query.get_or_404(pid)
    return render_template('product_detail.html', product=p)
# Cart
@app.route('/cart')
def view_cart():
    cart = session.get('cart', {})
    items = []
    total = 0
    for pid, qty in cart.items():
        p = Product.query.get(int(pid))
        if p:
            subtotal = p.price * qty
            items.append({'product': p, 'qty': qty, 'subtotal': subtotal})
            total += subtotal
    return render_template('cart.html', items=items, total=total)
@app.route('/cart/add/<int:pid>')
def add_to_cart(pid):
    cart = session.get('cart', {})
    cart[str(pid)] = cart.get(str(pid), 0) + 1
    session['cart'] = cart
    flash('Item added to cart')
    return redirect(request.referrer or url_for('products_list'))
@app.route('/cart/remove/<int:pid>')
def remove_from_cart(pid):
    cart = session.get('cart', {})
    cart.pop(str(pid), None)
    session['cart'] = cart
    flash('Item removed')
    return redirect(url_for('view_cart'))
@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    form = CheckoutForm()
    cart = session.get('cart', {})
    if not cart:
        flash('Cart is empty')
        return redirect(url_for('products_list'))
    if form.validate_on_submit():
        total = 0
        order = Order(customer_name=form.name.data, customer_address=form.address.data)
        db.session.add(order)
        db.session.flush()
        for pid, qty in cart.items():
            p = Product.query.get(int(pid))
            if p and p.stock >= qty:
                item = OrderItem(order_id=order.id, product_id=p.id, product_name=p.name, quantity=qty, unit_price=p.price)
                db.session.add(item)
                p.stock -= qty
                total += p.price * qty
        order.total_amount = total
        db.session.commit()
        session['cart'] = {}
        flash('Order placed successfully')
        return redirect(url_for('index'))
    return render_template('checkout.html', form=form)
# ---------------- Auth (Users) ----------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        existing = User.query.filter_by(username=form.username.data).first()
        if existing:
            flash('Username already taken')
            return redirect(url_for('register'))
        u = User(username=form.username.data, password=generate_password_hash(form.password.data))
        db.session.add(u)
        db.session.commit()
        flash('Registration successful — Please login')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)
@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and check_password_hash(user.password, form.password.data):
            session['user_id'] = user.id
            session['username'] = user.username
            flash('Logged in successfully')
            return redirect(url_for('index'))
        flash('Invalid credentials')
    return render_template('login.html', form=form)
@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('username', None)
    flash('Logged out')
    return redirect(url_for('index'))
# ---------------- Admin Routes ----------------
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    form = AdminLoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and check_password_hash(user.password, form.password.data) and user.is_admin:
            session['admin_logged_in'] = True
            flash('Logged in as admin')
            return redirect(url_for('admin_dashboard'))
        flash('Invalid credentials')
    return render_template('admin/login.html', form=form)
@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    flash('Logged out')
    return redirect(url_for('admin_login'))
from functools import wraps
def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin_logged_in'):
            flash('Admin login required')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated
@app.route('/admin')
@admin_required
def admin_dashboard():
    products = Product.query.all()
    orders = Order.query.order_by(Order.created_at.desc()).limit(10).all()
    return render_template('admin/dashboard.html', products=products, orders=orders)
@app.route('/admin/product/new', methods=['GET', 'POST'])
@admin_required
def admin_new_product():
    form = ProductForm()
    if form.validate_on_submit():
        p = Product(name=form.name.data, description=form.description.data, price=form.price.data, stock=form.stock.data)
        db.session.add(p)
        db.session.commit()
        flash('Product added')
        return redirect(url_for('admin_dashboard'))
    return render_template('admin/product_form.html', form=form)
@app.route('/admin/product/edit/<int:pid>', methods=['GET', 'POST'])
@admin_required
def admin_edit_product(pid):
    p = Product.query.get_or_404(pid)
    form = ProductForm(obj=p)
    if form.validate_on_submit():
        form.populate_obj(p)
        db.session.commit()
        flash('Product updated')
        return redirect(url_for('admin_dashboard'))
    return render_template('admin/product_form.html', form=form, product=p)
@app.route('/admin/orders')
@admin_required
def admin_orders():
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin/orders.html', orders=orders)
if __name__ == '__main__':
    app.run(debug=True)
