from flask import Flask, render_template, jsonify, send_file, request, redirect, url_for, flash, session, g
from flask_pymongo import PyMongo
from bson import json_util, ObjectId, Decimal128
from datetime import datetime, timedelta
import json
import os
from dotenv import load_dotenv
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from functools import wraps
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired
from flask_wtf.csrf import CSRFProtect, CSRFError

# Load environment variables
load_dotenv()

# Import de la configuration
from config import Config

# Import des modèles
from models import User, Session

app = Flask(__name__)
app.config.from_object(Config)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'votre_cle_secrete_par_defaut')
app.config['WTF_CSRF_ENABLED'] = False  # Désactivé temporairement pour le développement

class LoginForm(FlaskForm):
    username = StringField('Nom d\'utilisateur', validators=[DataRequired()])
    password = PasswordField('Mot de passe', validators=[DataRequired()])
    submit = SubmitField('Se connecter')

# Configuration de la base de données
app.config['MONGO_URI'] = 'mongodb://localhost:27017/sales_analytics'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=1)
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SECURE'] = not app.config['DEBUG']  # Secure en production
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

# Initialiser la protection CSRF
csrf = CSRFProtect(app)

# Initialize MongoDB
mongo = PyMongo(app)
db = mongo.db

# Ajouter db à l'application pour les modèles
app.db = db

# Vérifier la connexion à MongoDB
try:
    # Tester la connexion en listant les bases de données
    client = mongo.cx
    db_names = client.list_database_names()
    print("Bases de données disponibles:", db_names)
    
    # Vérifier si la base de données sales_analytics existe
    if 'sales_analytics' in db_names:
        db = client['sales_analytics']
        collections = db.list_collection_names()
        print("Collections dans sales_analytics:", collections)
        
        # Afficher le nombre de documents dans chaque collection
        for coll in collections:
            count = db[coll].count_documents({})
            print(f"{coll}: {count} documents")
    else:
        print("La base de données 'sales_analytics' n'existe pas")
        # Créer la base de données et les collections nécessaires
        db = client['sales_analytics']
        db.create_collection('users')
        db.create_collection('sessions')
        print("Base de données et collections créées avec succès")
        
except Exception as e:
    print(f"Erreur de connexion à MongoDB: {str(e)}")

# Décorateur pour les routes nécessitant une authentification
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Vérifier si l'utilisateur est connecté via la session
        if 'user_id' not in session:
            flash('Veuillez vous connecter pour accéder à cette page.', 'warning')
            return redirect(url_for('login', next=request.url))
            
        # Vérifier si la session est toujours valide
        if 'session_id' in session:
            session_data = Session.get(session['session_id'])
            if not session_data or session_data['user_id'] != session['user_id']:
                session.clear()
                flash('Votre session a expiré. Veuillez vous reconnecter.', 'warning')
                return redirect(url_for('login', next=request.url))
        
        # Ajouter l'utilisateur à g pour un accès facile dans les vues
        g.user = {
            'id': session['user_id'],
            'username': session.get('username'),
            'role': session.get('role', 'user')
        }
        
        return f(*args, **kwargs)
    return decorated_function

# Décorateur pour les routes nécessitant des droits d'administration
def admin_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not hasattr(g, 'user') or g.user.get('role') != 'admin':
            flash('Accès refusé. Droits administrateur requis.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def decimal_default(obj):
    if isinstance(obj, Decimal128):
        return float(str(obj))
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")

# Routes
@app.route('/')
def index():
    form = LoginForm()
    return render_template('landing.html', form=form)

@app.route('/admin/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.authenticate(form.username.data, form.password.data)
        if user:
            # Créer une nouvelle session
            session_data = Session.create(
                user_id=user['_id'],
                ip_address=request.remote_addr,
                user_agent=request.user_agent.string
            )
            
            if session_data:
                # Mettre à jour la session utilisateur
                session.permanent = True
                session['user_id'] = user['_id']
                session['username'] = user['username']
                session['role'] = user.get('role', 'user')
                session['session_id'] = str(session_data.inserted_id)
                
                # Journaliser la connexion
                app.logger.info(f"Utilisateur {user['username']} connecté depuis {request.remote_addr}")
                
                # Rediriger vers la page demandée ou le tableau de bord
                next_page = request.args.get('next')
                return redirect(next_page or url_for('dashboard'))
            else:
                flash('Erreur lors de la création de la session', 'danger')
        else:
            # Journaliser la tentative de connexion échouée
            app.logger.warning(f"Tentative de connexion échouée pour l'utilisateur {form.username.data} depuis {request.remote_addr}")
            flash('Nom d\'utilisateur ou mot de passe incorrect', 'danger')
    
    return render_template('landing.html', form=form)

@app.route('/logout')
def logout():
    # Invalider la session côté serveur
    if 'session_id' in session:
        Session.invalidate(session['session_id'])
    
    # Nettoyer la session côté client
    session.clear()
    
    flash('Vous avez été déconnecté avec succès.', 'success')
    return redirect(url_for('index'))

# Tableau de bord admin
@app.route('/dashboard')
@login_required
def dashboard():
    # Ici, vous pouvez ajouter des statistiques ou des données pour le tableau de bord
    stats = {
        'total_sales': db.sales.count_documents({}),
        'total_products': db.products.count_documents({}),
        'total_employees': db.employes.count_documents({}),
        'recent_orders': list(db.sales.find().sort('saleDate', -1).limit(5))
    }
    
    return render_template('index.html', stats=stats)

# Redirection de l'ancienne route index vers le dashboard
@app.route('/index')
@login_required
def old_index():
    return redirect(url_for('dashboard'))

@app.route('/products')
def products():
    return render_template('products.html')

@app.route('/api/products', methods=['GET'])
def get_products():
    try:
        # Vérifier si la collection products existe
        if 'products' not in mongo.db.list_collection_names():
            return jsonify({
                'status': 'error',
                'message': 'La collection products n\'existe pas'
            }), 404

        # Récupérer les paramètres de requête
        search = request.args.get('search', '')
        category = request.args.get('category', '')
        
        # Construire la requête
        query = {}
        if search:
            query['$or'] = [
                {'name': {'$regex': search, '$options': 'i'}},
                {'description': {'$regex': search, '$options': 'i'}}
            ]
        if category:
            query['category'] = category

        # Récupérer les produits
        products_cursor = mongo.db.products.find(
            query,
            {'name': 1, 'description': 1, 'price': 1, 'stock': 1, 'category': 1, 'createdAt': 1, '_id': 1}
        )

        # Convertir les ObjectId en chaînes et gérer les Decimal128
        products = []
        for product in products_cursor:
            product['_id'] = str(product['_id'])
            if 'price' in product and isinstance(product['price'], Decimal128):
                product['price'] = float(str(product['price']))
            if 'stock' in product and isinstance(product['stock'], Decimal128):
                product['stock'] = int(str(product['stock']))
            products.append(product)

        return jsonify({
            'status': 'success',
            'data': products
        })
        
    except Exception as e:
        app.logger.error(f"Erreur dans get_products: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Erreur lors de la récupération des produits'
        }), 500

@app.route('/api/products', methods=['POST'])
def create_product():
    try:
        data = request.get_json()
        
        # Validation des données
        if not data.get('name'):
            return jsonify({'status': 'error', 'message': 'Le nom du produit est requis'}), 400
        
        # Création du produit
        product = {
            'name': data['name'],
            'description': data.get('description', ''),
            'price': float(data.get('price', 0)),
            'stock': int(data.get('stock', 0)),
            'category': data.get('category', 'Non catégorisé'),
            'isActive': data.get('isActive', True),
            'createdAt': datetime.utcnow(),
            'updatedAt': datetime.utcnow()
        }
        
        # Insérer le produit dans la base de données
        result = mongo.db.products.insert_one(product)
        product['_id'] = str(result.inserted_id)
        
        return jsonify({
            'status': 'success',
            'message': 'Produit créé avec succès',
            'data': product
        }), 201
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Erreur lors de la création du produit: {str(e)}'
        }), 500

@app.route('/api/products/<product_id>', methods=['PUT'])
def update_product(product_id):
    try:
        data = request.get_json()
        
        # Vérifier si le produit existe
        product = mongo.db.products.find_one({'_id': ObjectId(product_id)})
        if not product:
            return jsonify({'status': 'error', 'message': 'Produit non trouvé'}), 404
        
        # Mise à jour du produit
        updates = {
            'name': data.get('name', product['name']),
            'description': data.get('description', product.get('description', '')),
            'price': float(data.get('price', product['price'])),
            'stock': int(data.get('stock', product['stock'])),
            'category': data.get('category', product.get('category', 'Non catégorisé')),
            'isActive': data.get('isActive', product.get('isActive', True)),
            'updatedAt': datetime.utcnow()
        }
        
        # Mettre à jour le produit dans la base de données
        mongo.db.products.update_one(
            {'_id': ObjectId(product_id)},
            {'$set': updates}
        )
        
        # Récupérer le produit mis à jour
        updated_product = mongo.db.products.find_one({'_id': ObjectId(product_id)})
        updated_product['_id'] = str(updated_product['_id'])
        
        return jsonify({
            'status': 'success',
            'message': 'Produit mis à jour avec succès',
            'data': updated_product
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Erreur lors de la mise à jour du produit: {str(e)}'
        }), 500

@app.route('/api/products/<product_id>', methods=['DELETE'])
def delete_product(product_id):
    try:
        # Vérifier si le produit existe
        product = mongo.db.products.find_one({'_id': ObjectId(product_id)})
        if not product:
            return jsonify({'status': 'error', 'message': 'Produit non trouvé'}), 404
        
        # Supprimer le produit de la base de données
        mongo.db.products.delete_one({'_id': ObjectId(product_id)})
        
        return jsonify({
            'status': 'success',
            'message': 'Produit supprimé avec succès'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Erreur lors de la suppression du produit: {str(e)}'
        }), 500

@app.route('/api/sales/summary')
def get_sales_summary():
    try:
        sales_db = mongo.cx['sales_analytics']
        
        # 1. Total des ventes
        total_sales = sales_db.sales.count_documents({})
        
        # 2. Chiffre d'affaires total
        pipeline = [
            {"$unwind": "$items"},
            {"$group": {
                "_id": None,
                "total_revenue": {"$sum": {"$multiply": ["$items.price", "$items.quantity"]}}
            }}
        ]
        revenue_result = list(sales_db.sales.aggregate(pipeline))
        total_revenue = float(str(revenue_result[0]['total_revenue'])) if revenue_result else 0
        
        # 3. Clients uniques
        unique_customers = len(sales_db.sales.distinct("customer.email"))
        
        # 4. Produits les plus vendus
        pipeline = [
            {"$unwind": "$items"},
            {"$group": {
                "_id": "$items.name",
                "total_quantity": {"$sum": "$items.quantity"},
                "total_revenue": {"$sum": {"$multiply": ["$items.price", "$items.quantity"]}}
            }},
            {"$sort": {"total_quantity": -1}},
            {"$limit": 5}
        ]
        top_products = list(sales_db.sales.aggregate(pipeline))
        
        # 5. Tendance des ventes (par mois)
        pipeline = [
            {"$unwind": "$items"},
            {"$group": {
                "_id": {
                    "year": {"$year": "$saleDate"},
                    "month": {"$month": "$saleDate"}
                },
                "total_sales": {"$sum": 1},
                "total_revenue": {"$sum": {"$multiply": ["$items.price", "$items.quantity"]}},
                "items_sold": {"$sum": "$items.quantity"}
            }},
            {"$sort": {"_id.year": 1, "_id.month": 1}}
        ]
        sales_trend = list(sales_db.sales.aggregate(pipeline))
        
        # 6. Utilisation des coupons
        coupon_usage = list(sales_db.sales.aggregate([
            {"$group": {
                "_id": "$couponUsed",
                "count": {"$sum": 1},
                "total_revenue": {"$sum": {"$reduce": {
                    "input": "$items",
                    "initialValue": 0,
                    "in": {"$add": ["$$value", {"$multiply": ["$$this.price", "$$this.quantity"]}]}
                }}}
            }}
        ]))
        
        # 7. Répartition par magasin
        store_stats = list(sales_db.sales.aggregate([
            {"$unwind": "$items"},
            {"$group": {
                "_id": "$storeLocation",
                "total_sales": {"$sum": 1},
                "total_revenue": {"$sum": {"$multiply": ["$items.price", "$items.quantity"]}}
            }},
            {"$sort": {"total_revenue": -1}}
        ]))
        
        return jsonify({
            "status": "success",
            "data": {
                "total_sales": total_sales,
                "total_revenue": total_revenue,
                "unique_customers": unique_customers,
                "top_products": [{
                    "name": p["_id"],
                    "quantity": p["total_quantity"],
                    "revenue": float(str(p["total_revenue"]))
                } for p in top_products],
                "sales_trend": [{
                    "date": f"{t['_id']['year']}-{t['_id']['month']:02d}",
                    "total_sales": t["total_sales"],
                    "total_revenue": float(str(t["total_revenue"])),
                    "items_sold": t["items_sold"]
                } for t in sales_trend],
                "coupon_usage": [{
                    "coupon_used": str(u["_id"]),
                    "count": u["count"],
                    "revenue": float(str(u["total_revenue"]))
                } for u in coupon_usage],
                "store_stats": [{
                    "store": s["_id"],
                    "total_sales": s["total_sales"],
                    "total_revenue": float(str(s["total_revenue"]))
                } for s in store_stats]
            }
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

@app.route('/api/employees', methods=['GET', 'POST'])
def handle_employees():
    if request.method == 'GET':
        try:
            db = mongo.cx['gescom']
            employees = list(db.employes.find({}))
            
            # Convertir ObjectId en string et formater les données
            formatted_employees = []
            for emp in employees:
                emp['_id'] = str(emp['_id'])
                # Assurer que tous les champs requis existent
                emp.setdefault('email', 'N/A')
                emp.setdefault('poste', 'Non spécifié')
                emp.setdefault('anciennete', 0)
                emp.setdefault('adresse', {'ville': 'N/A', 'codepostal': 'N/A'})
                emp.setdefault('date_embauche', datetime.utcnow())
                formatted_employees.append(emp)
            
            return jsonify({
                'status': 'success',
                'data': formatted_employees
            })
        except Exception as e:
            app.logger.error(f"Erreur dans get_employees: {str(e)}")
            return jsonify({
                'status': 'error',
                'message': str(e)
            }), 500
    
    elif request.method == 'POST':
        try:
            data = request.get_json()
            
            # Validation des champs requis
            required_fields = ['firstName', 'lastName', 'email', 'position']
            for field in required_fields:
                if not data.get(field):
                    return jsonify({
                        'status': 'error',
                        'message': f'Le champ {field} est requis'
                    }), 400
            
            # Préparer les données pour l'insertion
            employee_data = {
                'nom': data['lastName'],
                'prenom': data['firstName'],
                'email': data['email'],
                'poste': data['position'],
                'anciennete': 0,
                'date_embauche': datetime.utcnow(),
                'adresse': {
                    'ville': data.get('adresse', {}).get('ville', 'Non spécifiée'),
                    'codepostal': data.get('adresse', {}).get('codepostal', '00000')
                }
            }
            
            # Insérer dans la base de données
            db = mongo.cx['gescom']
            result = db.employes.insert_one(employee_data)
            employee_data['_id'] = str(result.inserted_id)
            
            return jsonify({
                'status': 'success',
                'message': 'Employé ajouté avec succès',
                'data': employee_data
            }), 201
            
        except Exception as e:
            app.logger.error(f"Erreur lors de l'ajout d'un employé: {str(e)}")
            return jsonify({
                'status': 'error',
                'message': str(e)
            }), 500

@app.route('/export/csv/sales')
def export_sales_csv():
    try:
        sales = list(mongo.cx['sales_analytics'].sales.aggregate([
            {"$unwind": "$items"},
            {"$project": {
                "_id": 0,
                "date": {"$dateToString": {"date": "$saleDate", "format": "%Y-%m-%d"}},
                "store": "$storeLocation",
                "product": "$items.name",
                "quantity": "$items.quantity",
                "price": "$items.price",
                "total": {"$multiply": ["$items.price", "$items.quantity"]},
                "coupon_used": {"$ifNull": ["$couponUsed", False]},
                "purchase_method": "$purchaseMethod",
                "customer_email": "$customer.email",
                "customer_age": "$customer.age",
                "customer_gender": "$customer.gender"
            }}
        ]))
        
        output = BytesIO()
        if sales:
            import csv
            fieldnames = sales[0].keys()
            writer = csv.DictWriter(output, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(sales)
        
        output.seek(0)
        return send_file(
            output,
            mimetype='text/csv',
            as_attachment=True,
            download_name='sales_export.csv'
        )
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

@app.route('/export/pdf/report')
def export_pdf_report():
    try:
        # Récupérer les données
        sales_data = mongo.cx['sales_analytics'].sales.aggregate([
            {"$unwind": "$items"},
            {"$group": {
                "_id": None,
                "total_sales": {"$sum": 1},
                "total_revenue": {"$sum": {"$multiply": ["$items.price", "$items.quantity"]}},
                "avg_order_value": {"$avg": {"$multiply": ["$items.price", "$items.quantity"]}}
            }}
        ]).next()

        top_products = list(mongo.cx['sales_analytics'].sales.aggregate([
            {"$unwind": "$items"},
            {"$group": {
                "_id": "$items.name",
                "total_quantity": {"$sum": "$items.quantity"},
                "total_revenue": {"$sum": {"$multiply": ["$items.price", "$items.quantity"]}}
            }},
            {"$sort": {"total_quantity": -1}},
            {"$limit": 5}
        ]))

        # Créer le PDF
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        elements = []

        # Titre
        elements.append(Paragraph("Rapport d'Analyse des Ventes", styles['Title']))
        elements.append(Spacer(1, 12))

        # Date de génération
        elements.append(Paragraph(f"Généré le: {datetime.now().strftime('%d/%m/%Y %H:%M')}", styles['Normal']))
        elements.append(Spacer(1, 24))

        # Résumé des ventes
        elements.append(Paragraph("Résumé des Ventes", styles['Heading2']))
        elements.append(Spacer(1, 12))

        # Tableau des KPI
        kpi_data = [
            ["Métrique", "Valeur"],
            ["Total des ventes", f"{sales_data['total_sales']:,}"],
            ["Chiffre d'affaires total", f"{float(str(sales_data['total_revenue'])):,.2f} €"],
            ["Panier moyen", f"{float(str(sales_data['avg_order_value'])):,.2f} €"]
        ]

        kpi_table = Table(kpi_data, colWidths=[200, 200])
        kpi_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(kpi_table)
        elements.append(Spacer(1, 24))

        # Meilleurs produits
        elements.append(Paragraph("Top 5 des Produits", styles['Heading2']))
        elements.append(Spacer(1, 12))

        product_data = [["Produit", "Quantité", "Chiffre d'affaires"]]
        for p in top_products:
            product_data.append([
                p['_id'],
                str(p['total_quantity']),
                f"{float(str(p['total_revenue'])):,.2f} €"
            ])

        product_table = Table(product_data, colWidths=[250, 100, 150])
        product_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(product_table)

        # Générer le PDF
        doc.build(elements)
        buffer.seek(0)

        return send_file(
            buffer,
            as_attachment=True,
            download_name='rapport_ventes.pdf',
            mimetype='application/pdf'
        )

    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

@app.route('/employees')
def employees_page():
    return render_template('employees.html')

@app.route('/api/employees', methods=['GET'])
def get_employees_list():
    try:
        db = mongo.cx['gescom']
        employees = list(db.employes.aggregate([
            {
                '$project': {
                    'nom': 1,
                    'prenom': 1,
                    'email': {'$ifNull': ['$email', 'N/A']},
                    'poste': {'$ifNull': ['$poste', 'Non spécifié']},
                    'anciennete': {'$ifNull': ['$anciennete', 0]},
                    'date_embauche': {
                        '$dateToString': {
                            'date': '$date_embauche',
                            'format': '%Y-%m-%d'
                        }
                    },
                    'adresse': {
                        'ville': {'$ifNull': ['$adresse.ville', 'N/A']}
                    },
                    'tel': {'$ifNull': ['$tel', 'N/A']},
                    'prime': {'$ifNull': ['$prime', 0]},
                    '_id': {'$toString': '$_id'}
                }
            }
        ]))
        
        return jsonify({
            'status': 'success',
            'data': employees
        })
    except Exception as e:
        app.logger.error(f"Erreur dans get_employees_list: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/employees', methods=['POST'])
def add_employee():
    try:
        data = request.get_json()
        
        # Préparer les données pour l'insertion dans la collection employes
        employee_data = {
            'nom': data.get('lastName'),
            'prenom': data.get('firstName'),
            'email': data.get('email'),
            'poste': data.get('position'),
            'date_embauche': datetime.utcnow(),
            'anciennete': 0,
            'adresse': {
                'numero': 0,
                'codepostal': '00000',
                'ville': 'Non spécifiée'
            }
        }
        
        # Insérer dans la base de données gescom
        db = mongo.cx['gescom']
        result = db.employes.insert_one(employee_data)
        
        return jsonify({
            'status': 'success',
            'message': 'Employé ajouté avec succès',
            'id': str(result.inserted_id)
        }), 201
    except Exception as e:
        app.logger.error(f"Erreur lors de l'ajout d'un employé: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400

@app.route('/api/employees/<employee_id>', methods=['GET'])
def get_employee(employee_id):
    try:
        db = mongo.cx['gescom']
        employee = db.employes.find_one({'_id': ObjectId(employee_id)})
        
        if not employee:
            return jsonify({
                'status': 'error',
                'message': 'Employé non trouvé'
            }), 404
            
        # Convert ObjectId to string for JSON serialization
        employee['_id'] = str(employee['_id'])
        
        return jsonify({
            'status': 'success',
            'data': employee
        })
    except Exception as e:
        app.logger.error(f"Erreur dans get_employee: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/employees/<employee_id>', methods=['PUT'])
def update_employee(employee_id):
    try:
        data = request.json
        db = mongo.cx['gescom']
        
        # Prepare update data
        update_data = {
            'nom': data.get('nom'),
            'prenom': data.get('prenom'),
            'email': data.get('email'),
            'poste': data.get('poste'),
            'tel': data.get('tel'),
            'prime': float(data.get('prime', 0)),
            'date_embauche': data.get('date_embauche'),
            'anciennete': int(data.get('anciennete', 0)),
            'adresse': {
                'ville': data.get('adresse', {}).get('ville'),
                'codepostal': data.get('adresse', {}).get('codepostal')
            }
        }
        
        # Update the employee
        result = db.employes.update_one(
            {'_id': ObjectId(employee_id)},
            {'$set': update_data}
        )
        
        if result.matched_count == 0:
            return jsonify({
                'status': 'error',
                'message': 'Employé non trouvé'
            }), 404
            
        return jsonify({
            'status': 'success',
            'message': 'Employé mis à jour avec succès'
        })
    except Exception as e:
        app.logger.error(f"Erreur dans update_employee: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/employees/<employee_id>', methods=['DELETE'])
def delete_employee(employee_id):
    try:
        db = mongo.cx['gescom']
        result = db.employes.delete_one({'_id': ObjectId(employee_id)})
        
        if result.deleted_count == 0:
            return jsonify({
                'status': 'error',
                'message': 'Employé non trouvé'
            }), 404
            
        return jsonify({
            'status': 'success',
            'message': 'Employé supprimé avec succès'
        })
    except Exception as e:
        app.logger.error(f"Erreur dans delete_employee: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/products/analytics')
def get_products_analytics():
    try:
        db = mongo.cx['sales_analytics']
        
        # 1. Statistiques globales
        total_products = db.products.count_documents({})
        out_of_stock = db.products.count_documents({'stock': 0})
        low_stock = db.products.count_documents({'stock': {'$gt': 0, '$lt': 10}})
        
        # 2. Catégories de produits
        categories = db.products.aggregate([
            {'$group': {
                '_id': '$category',
                'count': {'$sum': 1},
                'total_stock': {'$sum': '$stock'}
            }},
            {'$sort': {'count': -1}}
        ])
        
        # 3. Produits les plus vendus (depuis les ventes)
        top_selling = db.sales.aggregate([
            {'$unwind': '$items'},
            {'$group': {
                '_id': '$items.name',
                'total_quantity': {'$sum': '$items.quantity'},
                'total_revenue': {'$sum': {'$multiply': ['$items.price', '$items.quantity']}}
            }},
            {'$sort': {'total_quantity': -1}},
            {'$limit': 5}
        ])
        
        # 4. Tendance des ventes par catégorie (30 derniers jours)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        sales_by_category = db.sales.aggregate([
            {'$match': {'saleDate': {'$gte': thirty_days_ago}}},
            {'$unwind': '$items'},
            {'$group': {
                '_id': {
                    'category': '$items.category',
                    'date': {'$dateToString': {'date': '$saleDate', 'format': '%Y-%m-%d'}}
                },
                'total_sales': {'$sum': 1},
                'total_revenue': {'$sum': {'$multiply': ['$items.price', '$items.quantity']}},
                'items_sold': {'$sum': '$items.quantity'}
            }},
            {'$group': {
                '_id': '$_id.category',
                'sales_data': {
                    '$push': {
                        'date': '$_id.date',
                        'sales': '$total_sales',
                        'revenue': '$total_revenue'
                    }
                }
            }}
        ])
        
        return jsonify({
            'status': 'success',
            'data': {
                'total_products': total_products,
                'out_of_stock': out_of_stock,
                'low_stock': low_stock,
                'categories': list(categories),
                'top_selling': list(top_selling),
                'sales_trend': list(sales_by_category)
            }
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

# Fonction pour formater les données pour les graphiques
def format_chart_data(data, labels, values):
    return {
        'labels': [str(item[labels]) for item in data],
        'values': [float(str(item[values])) for item in data]
    }

# Gestion des erreurs 404
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

# Gestion des erreurs 500
@app.errorhandler(500)
def internal_server_error(e):
    return render_template('500.html'), 500

# Gestion du profil utilisateur
@app.route('/profile')
@login_required
def profile():
    """Afficher et gérer le profil de l'utilisateur connecté"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Récupérer les informations de l'utilisateur
    user = db.users.find_one({'_id': ObjectId(session['user_id'])})
    if not user:
        session.clear()
        flash('Utilisateur non trouvé. Veuillez vous reconnecter.', 'danger')
        return redirect(url_for('login'))
    
    # Formater les données pour l'affichage
    user_data = {
        'username': user.get('username'),
        'email': user.get('email'),
        'role': user.get('role', 'user'),
        'created_at': user.get('created_at', datetime.utcnow()).strftime('%d/%m/%Y'),
        'last_login': user.get('last_login', datetime.utcnow()).strftime('%d/%m/%Y %H:%M') if user.get('last_login') else 'Jamais'
    }
    
    return render_template('profile.html', user=user_data)

# Gestion des erreurs 401 - Non autorisé
@app.errorhandler(401)
def unauthorized(error):
    return render_template('errors/401.html'), 401

# Gestion des erreurs 403 - Interdit
@app.errorhandler(403)
def forbidden(error):
    return render_template('errors/403.html'), 403

# Gestion des erreurs 404 - Non trouvé
@app.errorhandler(404)
def not_found_error(error):
    return render_template('errors/404.html'), 404

# Gestion des erreurs 500 - Erreur serveur
@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('errors/500.html'), 500

# Gestion des erreurs CSRF
@app.errorhandler(CSRFError)
def handle_csrf_error(e):
    return render_template('errors/csrf_error.html', reason=e.description), 400

# Avant chaque requête
@app.before_request
def before_request():
    # Initialiser g.user à None pour les requêtes non authentifiées
    g.user = None
    
    # Vérifier l'authentification pour les routes protégées
    if 'user_id' in session:
        g.user = {
            'id': session['user_id'],
            'username': session.get('username'),
            'role': session.get('role', 'user')
        }
    
    # Forcer HTTPS en production
    if not app.debug and not request.is_secure:
        url = request.url.replace('http://', 'https://', 1)
        code = 301
        return redirect(url, code=code)

# Après chaque requête
@app.after_request
def after_request(response):
    # Ajouter des en-têtes de sécurité
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    
    # En production, activer HSTS
    if not app.debug:
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    
    return response

# Commande pour créer un utilisateur admin
@app.cli.command('create-admin')
def create_admin():
    """Crée un utilisateur administrateur"""
    import getpass
    from werkzeug.security import generate_password_hash
    
    print("Création d'un nouvel administrateur")
    username = input("Nom d'utilisateur: ")
    email = input("Email: ")
    password = getpass.getpass("Mot de passe: ")
    confirm = getpass.getpass("Confirmer le mot de passe: ")
    
    if password != confirm:
        print("Les mots de passe ne correspondent pas")
        return
    
    # Vérifier si l'utilisateur existe déjà
    if db.users.find_one({'$or': [{'username': username}, {'email': email}]}):
        print("Un utilisateur avec ce nom ou cet email existe déjà")
        return
    
    # Créer l'utilisateur admin
    user_data = {
        'username': username,
        'email': email,
        'password': generate_password_hash(password),
        'role': 'admin',
        'created_at': datetime.utcnow(),
        'is_active': True
    }
    
    result = db.users.insert_one(user_data)
    if result.inserted_id:
        print(f"Administrateur {username} créé avec succès!")
    else:
        print("Erreur lors de la création de l'administrateur")

if __name__ == '__main__':
    # Créer les dossiers nécessaires s'ils n'existent pas
    os.makedirs('static/uploads', exist_ok=True)
    os.makedirs('templates/errors', exist_ok=True)
    
    # Lancer l'application
    app.run(host=app.config['HOST'], port=app.config['PORT'], debug=app.config['DEBUG'])