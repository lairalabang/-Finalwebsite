from flask import Flask, render_template, request, redirect, session, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.secret_key = "labang"

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///lsbags.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

# =====================
# MODELS
# =====================
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    price = db.Column(db.Float, nullable=False)
    image = db.Column(db.String(300), nullable=False)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    total_price = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(20), default="Pending")
    product = db.relationship('Product')

# ROUTES
# =====================

@app.route('/')
def landing():
    return render_template('landingpage.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('new_username')
        password = request.form.get('new_password')

        if not username or not password:
            return render_template('register.html', error="Please fill in all fields.")

        user = User.query.filter_by(username=username).first()
        if user:
            return render_template('register.html', error="Username already exists.")

        new_user = User(username=username)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        session['username'] = username
        flash("Registration successful!", "success")
        return redirect(url_for('home'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        user = User.query.filter_by(username=username).first()
        if not user:
            return render_template('login.html', error="User not found.")

        if not user.check_password(password):
            return render_template('login.html', error="Incorrect password.")

        session['username'] = username
        flash("Login successful!", "success")
        return redirect(url_for('home'))

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('landing'))


@app.route('/home.html')
def home():
    if 'username' not in session:
        return redirect(url_for('login'))
    user = User.query.filter_by(username=session['username']).first()
    is_admin = getattr(user, 'is_admin', False) if user else False
    return render_template('home.html', username=session['username'], is_admin=is_admin)


# ⭐ FIXED: YOUR MISSING SHOP ROUTE
@app.route('/shop.html')
def shop():
    if 'username' not in session:
        return redirect(url_for('login'))

    user = User.query.filter_by(username=session['username']).first()
    is_admin = getattr(user, 'is_admin', False) if user else False
    products = Product.query.all()
    return render_template('shop.html', products=products, username=session['username'], is_admin=is_admin)


@app.route('/product')
def product():
    products = Product.query.all()
    return render_template('product.html', products=products)


@app.route('/order/<int:product_id>')
def order(product_id):
    if 'username' not in session:
        return redirect(url_for('login'))
    product = Product.query.get(product_id)
    if not product:
        flash("Product not found!", "error")
        return redirect(url_for('shop'))
    return render_template('order.html', product=product)


@app.route('/checkout/<int:product_id>', methods=['POST'])
def checkout(product_id):
    if 'username' not in session:
        return redirect(url_for('login'))

    product = Product.query.get(product_id)
    if not product:
        flash("Product not found!", "error")
        return redirect(url_for('shop'))

    try:
        quantity = max(1, int(request.form.get('quantity', 1)))
    except (TypeError, ValueError):
        quantity = 1

    payment = request.form.get('payment', '')
    total = product.price * quantity

    return render_template('checkout.html', product=product, quantity=quantity, total=total, payment=payment)

@app.route('/confirm_order/<int:product_id>', methods=['POST'])
def confirm_order(product_id):
    # User must be logged in
    if 'username' not in session:
        return redirect(url_for('login'))

    # Fetch product
    product = Product.query.get(product_id)
    if not product:
        flash("Product not found!", "error")
        return redirect(url_for('shop'))

    # Get form values
    try:
        quantity = max(1, int(request.form.get('quantity', 1)))
    except (TypeError, ValueError):
        quantity = 1

    payment = request.form.get('payment')

    if not payment:
        flash("Please select a payment method!", "error")
        return redirect(url_for('order', product_id=product_id))

    # Create new order
    new_order = Order(
        username=session['username'],
        product_id=product.id,
        quantity=quantity,
        total_price=product.price * quantity,
        payment_method=payment,
        status="Pending"
    )

    db.session.add(new_order)
    db.session.commit()

    # Show confirmation page
    return render_template(
        'confirm_order.html',
        product=product,
        quantity=quantity,
        total=product.price * quantity,
        payment=payment
    )

@app.route('/admin')
def admin_dashboard():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    # Check if user is admin
    user = User.query.filter_by(username=session['username']).first()
    is_admin = getattr(user, 'is_admin', False) if user else False
    if not user or not is_admin:
        flash("Access denied. Admin privileges required.", "error")
        return redirect(url_for('home'))
    
    orders = Order.query.all()
    total_orders = len(orders)
    pending_orders = len([o for o in orders if o.status == 'Pending'])
    approved_orders = len([o for o in orders if o.status == 'Approved'])
    total_revenue = sum([o.total_price for o in orders if o.status == 'Approved'])
    total_users = User.query.count()
    total_products = Product.query.count()
    
    return render_template('admin_dashboard.html', 
                         orders=orders,
                         total_orders=total_orders,
                         pending_orders=pending_orders,
                         approved_orders=approved_orders,
                         total_revenue=total_revenue,
                         total_users=total_users,
                         total_products=total_products)


@app.route('/approve/<int:order_id>')
def approve_order(order_id):
    if 'username' not in session:
        return redirect(url_for('login'))
    
    # Check if user is admin
    user = User.query.filter_by(username=session['username']).first()
    is_admin = getattr(user, 'is_admin', False) if user else False
    if not user or not is_admin:
        flash("Access denied. Admin privileges required.", "error")
        return redirect(url_for('home'))
    
    order = Order.query.get(order_id)
    if order:
        order.status = "Approved"
        db.session.commit()
        flash("Order approved!", "success")
    return redirect(url_for('admin_dashboard'))


@app.route('/my-orders')
def my_orders():
    if 'username' not in session:
        return redirect(url_for('login'))
    user = User.query.filter_by(username=session['username']).first()
    is_admin = getattr(user, 'is_admin', False) if user else False
    user_orders = Order.query.filter_by(username=session['username']).order_by(Order.id.desc()).all()
    return render_template('my_orders.html', orders=user_orders, username=session['username'], is_admin=is_admin)


@app.route('/about.html')
def about():
    return render_template('about.html')


@app.route('/index.html')
def index():
    return render_template('index.html')


@app.route('/contact.html')
def contact():
    return render_template('contact.html')


if __name__ == '__main__':
    with app.app_context():
        # Create tables only if they don't exist (preserves existing data)
        db.create_all()

        # Seed initial products only if database is empty
        if not Product.query.first():
            products = [
                Product(name="Classic Tote Bag", price=1200, image="images/tote.jpg"),
                Product(name="Mini Shoulder Bag", price=900, image="images/blee.jpg"),
                Product(name="Elegant Handbag", price=1500, image="images/white.jpg"),
            ]
            db.session.bulk_save_objects(products)
            db.session.commit()
            print("Database initialized with sample products!")
        else:
            print("Database already exists with data. Preserving existing records.")

        # Migrate existing users: add is_admin column if missing
        try:
            # Try to add is_admin column to existing users if it doesn't exist
            from sqlalchemy import text
            try:
                db.session.execute(text("ALTER TABLE user ADD COLUMN is_admin BOOLEAN DEFAULT 0"))
                db.session.commit()
                print("Added is_admin column to existing database.")
            except Exception as e:
                # Column might already exist, which is fine
                db.session.rollback()
                pass
        except Exception as e:
            # If ALTER TABLE fails, the column probably already exists
            pass

        # Create default admin user 'admin' if it doesn't exist
        admin_user = User.query.filter_by(username='admin').first()
        if not admin_user:
            admin = User(username='admin', is_admin=True)
            admin.set_password('admin123')  # Change this password in production!
            db.session.add(admin)
            db.session.commit()
            print("Default admin user created: username='admin', password='admin123'")
        else:
            # Ensure admin user has admin privileges
            try:
                if not getattr(admin_user, 'is_admin', False):
                    admin_user.is_admin = True
                    db.session.commit()
                    print("Admin privileges granted to existing admin user.")
            except Exception:
                # If is_admin doesn't exist yet, it will be added by migration above
                pass

        # Make 'laira' user as admin
        laira_user = User.query.filter_by(username='laira').first()
        if laira_user:
            # If laira user exists, grant admin privileges
            try:
                if not getattr(laira_user, 'is_admin', False):
                    laira_user.is_admin = True
                    db.session.commit()
                    print("Admin privileges granted to user 'laira'.")
                else:
                    print("User 'laira' already has admin privileges.")
            except Exception:
                laira_user.is_admin = True
                db.session.commit()
                print("Admin privileges granted to user 'laira'.")
        else:
            # If laira user doesn't exist, create it as admin
            laira = User(username='laira', is_admin=True)
            laira.set_password('12345')  # Default password - change this!
            db.session.add(laira)
            db.session.commit()
            print("Admin user 'laira' created with admin privileges. Default password: 'laira123'")

    app.run(debug=True)
