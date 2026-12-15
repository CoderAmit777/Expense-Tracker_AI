import os
from dotenv import load_dotenv
from flask import Flask,request,jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager,jwt_required,create_access_token,create_refresh_token,get_jwt_identity,get_jwt
from werkzeug.security import generate_password_hash,check_password_hash
from datetime import datetime,timezone
app = Flask(__name__)

load_dotenv()
print('DEBUG_URI:', repr(os.getenv('URI')))


app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('URI')
app.config['JWT_SECRET_KEY'] = os.getenv('KEY')

db = SQLAlchemy(app)
jwt = JWTManager(app)

class Expense(db.Model):
    id = db.Column(db.Integer, primary_key = True)
    title = db.Column(db.String(50), nullable = False)
    money = db.Column(db.String(100000), nullable = False)
    time = db.Column(db.DateTime, nullable = False, default=lambda: datetime.now(timezone.utc))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable = False)

    def __repr__(self):
        return f"Title - {self.title} | Money - {self.money} | Time - {self.time}"

class User(db.Model):
    id = db.Column(db.Integer, primary_key = True)
    username = db.Column(db.String(50), nullable = False, unique = True)
    password_hash = db.Column(db.String(50), nullable=False)

class TokenBlocklist(db.Model):
    id = db.Column(db.Integer, primary_key = True)
    jti = db.Column(db.String, unique = True, nullable = False)
    created_by = db.Column(db.DateTime, nullable = False, default=lambda: datetime.now(timezone.utc))

with app.app_context():
    db.create_all()

@app.route('/register', methods = ['POST'])
def register():
    username = request.json.get('username')
    password = request.json.get('password')

    if not username or not password:
        return jsonify({"msg": "username and password required"})
    exist_user = User.query.filter_by(username=username).first()
    if exist_user:
        return jsonify({"msg": "Sorry username already exist, Try another "})
    hash_pw = generate_password_hash(password)
    data = User(username=username, password_hash=hash_pw)

    db.session.add(data)
    db.session.commit()

    return jsonify({"msg": "Registration successfull"})

@app.route('/login', methods=['POST'])
def login():
    username = request.json.get("username")
    password = request.json.get("password")

    if not username or not password:
        return jsonify({"msg": "username and password required"})
    exist_user = User.query.filter_by(username=username).first()
    if not exist_user or not check_password_hash(exist_user.password_hash,password):
        return jsonify({"msg": "bad username and password, if you new register first"})
    access_token = create_access_token(identity=str(exist_user.id))
    refresh_token = create_refresh_token(identity=str(exist_user.id))
    return f"Token_key - {access_token} \n Rfresh_key - {refresh_token}"

@app.route('/refresh', methods = ['POST'])
@jwt_required(refresh=True)
def refresh_token():
    current_user_id = get_jwt_identity()
    access_token = create_access_token(identity=current_user_id)
    return f"New_Token_key - {access_token}"

@jwt.token_in_blocklist_loader
def is_revoke(headers,playload):
    jti = playload['jti']
    exist = TokenBlocklist.query.filter_by(jti=jti).first()
    if exist:
        return True
    return False


@app.route('/logout', methods=['POST'])
@jwt_required(verify_type=False)
def logout():
    token = get_jwt()
    jti = token['jti']
    Ttype = token['type']
    data = TokenBlocklist(jti=jti)
    db.session.add(data)
    db.session.commit()
    return f" your {Ttype} token revoked"


@app.route('/', methods=['GET'])
@jwt_required()
def show_data():
    total = 0.0
    Total_expense = []
    current_user_id = int(get_jwt_identity())
    expense_data = Expense.query.filter_by(user_id=current_user_id).all()
    for data in expense_data:
        amount = float(data.money)
        total+=amount
        Expense_data = f"ID - {data.id}, Title - {data.title} \n Money - {data.money} \n Time - {data.time}"
        Total_expense.append(Expense_data)
    return jsonify({
        "All Expenses" : Total_expense,
        "Total Money spend" : total
    })

@app.route('/gt/<int:id>', methods = ['GET'])
@jwt_required()
def get_spec(id):
    current_user_id = int(get_jwt_identity())
    data = Expense.query.get_or_404(id)
    if current_user_id!=data.user_id:
        return jsonify({"msg": "you ar not Authorized user"})
    Data_Expense = f"ID - {data.id} \n Title - {data.title} Money - {data.money} \n Time - {data.time}"
    return Data_Expense


@app.route('/at', methods = ['POST'])
@jwt_required()
def add_data():
    current_user_id = int(get_jwt_identity())
    title = request.json.get("title")
    money = request.json.get("price")
    time = request.json.get("time")

    data = Expense(title=title,money=money,time=time,user_id=current_user_id)
    db.session.add(data)
    db.session.commit()

    return jsonify({"msg" : "Data added successfully"}), 200

@app.route('/ut/<int:id>', methods=['PUT'])
@jwt_required()
def update_data(id):

    current_id = int(get_jwt_identity())

    data = Expense.query.get_or_404(id)

    if current_id != data.user_id:
        return jsonify({"msg": "you are not Authorized user"})
    data.title = request.json.get("title",Expense.title)
    data.money = request.json.get("money",Expense.money)
    data.time = request.json.get("time",Expense.time)

    db.session.commit()
    return jsonify({"msg": "Data updated successfully"})

@app.route('/dt/<int:id>', methods=['DELETE'])
@jwt_required()
def delete_data(id):
    current_user_id = int(get_jwt_identity())
    data = Expense.query.get_or_404(id)
    if current_user_id!=data.user_id:
        return jsonify({"msg": "you are not Authorized user"})
    db.session.delete(data)
    db.session.commit()
    return jsonify({"msg": "Data deleted"})

if __name__=='__main__':
    app.run(debug=True)