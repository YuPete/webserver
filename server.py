"""
Columbia's COMS W4111.001 Introduction to Databases
Example Webserver
To run locally:
    python server.py
Go to http://localhost:8111 in your browser.
A debugger such as "pdb" may be helpful for debugging.
Read about it online.
"""

import os
from passlib.hash import pbkdf2_sha256

# accessible as a variable in index.html:
from sqlalchemy import *
from sqlalchemy.pool import NullPool
from sqlalchemy.engine import URL
from flask import Flask, request, render_template, g, redirect, Response, abort, session

tmpl_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")
app = Flask(__name__, template_folder=tmpl_dir)
app.secret_key = "peterAndKevin"


#
# The following is a dummy URI that does not connect to a valid database. You will need to modify it to connect to your Part 2 database in order to use the data.
#
# XXX: The URI should be in the format of:
#
#     postgresql://USER:PASSWORD@34.139.8.30/proj1part2
#
# For example, if you had username ab1234 and password 123123, then the following line would be:
#
#     DATABASEURI = "postgresql://ab1234:123123@34.139.8.30/proj1part2"
#
# Modify these with your own credentials you received from TA!
DATABASE_USERNAME = "kx2203"
DATABASE_PASSWRD = "804259"
DATABASE_HOST = "34.139.8.30"
DATABASEURI = URL.create(
    drivername="postgresql+psycopg",
    username=DATABASE_USERNAME,
    password=DATABASE_PASSWRD,
    host=DATABASE_HOST,
    port=5432,
    database="proj1part2",
)


#
# This line creates a database engine that knows how to connect to the URI above.
#
engine = create_engine(DATABASEURI)

#
# Example of running queries in your database
# Note that this will probably not work if you already have a table named 'test' in your database, containing meaningful data. This is only an example showing you how to run queries in your database using SQLAlchemy.
#
with engine.connect() as conn:
    create_table_command = """
	CREATE TABLE IF NOT EXISTS test (
		id serial,
		name text
	)
	"""
    res = conn.execute(text(create_table_command))
    insert_table_command = """INSERT INTO test(name) VALUES ('grace hopper'), ('alan turing'), ('ada lovelace')"""
    res = conn.execute(text(insert_table_command))
    # you need to commit for create, insert, update queries to reflect
    conn.commit()


@app.before_request
def before_request():
    """
    This function is run at the beginning of every web request
    (every time you enter an address in the web browser).
    We use it to setup a database connection that can be used throughout the request.

    The variable g is globally accessible.
    """
    try:
        g.conn = engine.connect()
    except:
        print("uh oh, problem connecting to database")
        import traceback

        traceback.print_exc()
        g.conn = None


@app.teardown_request
def teardown_request(exception):
    """
    At the end of the web request, this makes sure to close the database connection.
    If you don't, the database could run out of memory!
    """
    try:
        g.conn.close()
    except Exception as e:
        pass


#
# @app.route is a decorator around index() that means:
#   run index() whenever the user tries to access the "/" path using a GET request
#
# If you wanted the user to go to, for example, localhost:8111/foobar/ with POST or GET then you could use:
#
#       @app.route("/foobar/", methods=["POST", "GET"])
#
# PROTIP: (the trailing / in the path is important)
#
# see for routing: https://flask.palletsprojects.com/en/1.1.x/quickstart/#routing
# see for decorators: http://simeonfranklin.com/blog/2012/jul/1/python-decorators-in-12-steps/
#
@app.route("/")
def index():
    """
    request is a special object that Flask provides to access web request information:

    request.method:   "GET" or "POST"
    request.form:     if the browser submitted a form, this contains the data in the form
    request.args:     dictionary of URL arguments, e.g., {a:1, b:2} for http://localhost?a=1&b=2

    See its API: https://flask.palletsprojects.com/en/1.1.x/api/#incoming-request-data
    """

    # DEBUG: this is debugging code to see what request looks like
    # print(request.args)

    #
    # example of a database query
    #
    select_query = "SELECT movie_id, name FROM movie"
    # print(select_query)
    cursor = g.conn.execute(text(select_query))
    movies = []
    for result in cursor:
        movies.append(
            {
                "movie_id": result[0],
                "name": result[1],
            }
        )
    cursor.close()

    #
    # Flask uses Jinja templates, which is an extension to HTML where you can
    # pass data to a template and dynamically generate HTML based on the data
    # (you can think of it as simple PHP)
    # documentation: https://realpython.com/primer-on-jinja-templating/
    #
    # You can see an example template in templates/index.html
    #
    # context are the variables that are passed to the template.
    # for example, "data" key in the context variable defined below will be
    # accessible as a variable in index.html:
    #
    context = dict(data=movies)

    #
    # render_template looks in the templates/ folder for files.
    # for example, the below file reads template/index.html
    #
    return render_template("index.html", **context)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

#
#route to show listing of food
#
@app.route("/menu")
def menu():
    
    #This shows a list of all the menu items (dishes).
    #Each menu item links to its specific page (/item/<dish_id>).

    # Query all dishes from the MENU_ITEM table
    select_query = "SELECT * FROM menu_item ORDER BY name ASC"
    cursor = g.conn.execute(text(select_query))
    dishes = []

    for result in cursor:
        dishes.append({
            "dish_id": result[0],
            "name": result[1],
            "category": result[2],
            "price": result[3],
            "isalcoholic": result[4]
        }
    )
    cursor.close()

    context = dict(dishes=dishes)
    return render_template("menu.html", **context)

#
#Route to show individual dish details
#
@app.route("/item/<int:dish_id>")
def item_page(dish_id):

    select_query = """
    SELECT
        m.dish_id,
        m.name,
        m.category,
        m.price,
        m.isalcoholic,
        dt.name AS tag_name,
        a.name AS allergen_name
    FROM menu_item AS m
    LEFT JOIN menu_item_diet_tag
        ON menu_item_diet_tag.dish_id = m.dish_id
    LEFT JOIN dietary_tag AS dt
        ON menu_item_diet_tag.tag_id = dt.tag_id
    LEFT JOIN recipe_line
        ON recipe_line.dish_id = m.dish_id
    LEFT JOIN ingredient
        ON recipe_line.ingredient_id = ingredient.ingredient_id
    LEFT JOIN ingredient_allergen
        ON ingredient.ingredient_id = ingredient_allergen.ingredient_id
    LEFT JOIN allergen AS a
        ON ingredient_allergen.allergen_id = a.allergen_id
    WHERE m.dish_id = :dish_id"""

    cursor = g.conn.execute(text(select_query), {"dish_id": dish_id})
    result = cursor.fetchall()
    cursor.close()

    if not result:
        abort(404)

    row = result[0]
    dish_name = row[1]
    dish_category = row[2]
    dish_price = row[3]
    dish_isalcoholic = row[4]

    tag = set()
    allergen = set()
    for r in result:
        if r[5]:
            tag.add(r[5])
        if r[6]:
            allergen.add(r[6])

    dish = {
        "name": dish_name,
        "category": dish_category,
        "price": dish_price,
        "isalcoholic": dish_isalcoholic,
        "dietary_tags": tag,
        "allergens": allergen,
    }

    context = dict(dish=dish)
    return render_template("item.html", **context)

#
# Route to show individual movie details
#
@app.route("/movie/<int:movie_id>")
def movie_detail(movie_id):
    """
    Display details for a specific movie
    """
    select_query = "SELECT * FROM movie WHERE movie_id = :movie_id"
    cursor = g.conn.execute(text(select_query), {"movie_id": movie_id})
    select_query_screening = "SELECT * FROM screening WHERE movie_id = :movie_id"
    cursor2 = g.conn.execute(text(select_query_screening), {"movie_id": movie_id})
    result2 = cursor2.fetchone()
    result = cursor.fetchone()
    cursor.close()
    cursor2.close()

    if result is None:
        abort(404)

    movie = {
        "movie_id": result[0],
        "name": result[1],
        "genre": result[2],
        "hasgore": result[3],
        "rating": result[4],
        "duration_minutes": result[5],
        "startTime": result2[2],
        "auditorium": result2[3],
        "screening_id": result2[0],
    }

    context = dict(movie=movie)
    return render_template("movieDetail.html", **context)


@app.route("/reserve/<int:movie_id>")
def reserve(movie_id):
    total_screenings_query = """
    Select screening_id, starttime, auditorium_id
    From screening
    Where movie_id = :movie_id
    """

    cursor = g.conn.execute(text(total_screenings_query), {"movie_id": movie_id})
    screenings = []
    for result in cursor:
        screenings.append(
            {
                "screening_id": result[0],
                "starttime": result[1],
                "auditorium_id": result[2],
            }
        )
    cursor.close()

    movie_query = "SELECT name FROM movie WHERE movie_id = :movie_id"
    cursor = g.conn.execute(text(movie_query), {"movie_id": movie_id})
    movie_result = cursor.fetchone()
    movie_name = movie_result[0] if movie_result else "Unknown Movie"
    cursor.close()

    context = dict(screenings=screenings, movie_id=movie_id, movie_name=movie_name)
    return render_template("reserve.html", **context)


@app.route("/seats/<int:screening_id>", methods=["GET", "POST"])
def seats(screening_id):
    # Check if user is logged in
    if "customer_id" not in session:
        return redirect(f"/login?next=/seats/{screening_id}")

    if request.method == "POST":
        selected_seats = request.form.getlist("seat_id")  # list of seat_id's
        customer_id = session["customer_id"]
        rez_insert_query = """
        Insert into reservation (customer_id,screening_id,seat_id)
        values(:customer_id,:screening_id,:seat_id)
        """
        for sid in selected_seats:
            cursor = g.conn.execute(
                text(rez_insert_query),
                {
                    "customer_id": customer_id,
                    "screening_id": screening_id,
                    "seat_id": sid,
                },
            )
            cursor.close()
            g.conn.commit()

        #print(selected_seats)
        return redirect("/menu")

    # GET request - show available seats
    aud_id_query = (
        "Select auditorium_id from screening where screening_id = :screening_id"
    )
    cursor = g.conn.execute(text(aud_id_query), {"screening_id": screening_id})
    aud_result = cursor.fetchone()
    aud_id = aud_result[0]
    cursor.close()

    emptySeats_query = """
    Select seat_id,label
    From seat
    Where seat_id NOT IN (Select seat_id From reservation Where screening_id =:screening_id) 
    and auditorium_id = :auditorium_id 
    """
    freeSeats_cursor = g.conn.execute(
        text(emptySeats_query), {"screening_id": screening_id, "auditorium_id": aud_id}
    )
    seats = []
    for seat_id, label in freeSeats_cursor:
        seats.append({"seat_id": seat_id, "label": label})
    freeSeats_cursor.close()
    context = dict(screening_id=screening_id, seats=seats)
    return render_template("seats.html", **context)

@app.route("/order", methods=["GET", "POST"])
def order():
    # Check if user is logged in
    if "customer_id" not in session:
        return redirect("/login?next=/order")

    if request.method == "POST":
        all_items = g.conn.execute(text("SELECT dish_id, price FROM menu_item"))
        price_for_id = {}
        for r in all_items:
            dish_id = int(r[0])
            price = r[1]
            price = float(price)
            price_for_id[dish_id] = price
        
        quantity_for_id = {}
        for dish_id in price_for_id.keys():
            quantity_str = request.form.get(f"quantity_{dish_id}", "0")
            quantity = int(quantity_str)
            if quantity > 0:
                quantity_for_id[dish_id] = quantity

        total_cost = sum(quantity_for_id[dish_id] * price_for_id[dish_id] for dish_id in quantity_for_id)

        #new ID
        cursor = g.conn.execute(text("SELECT COALESCE(MAX(order_id), 0) + 1 FROM dining_order"))
        new_id = cursor.fetchone()[0]
        cursor.close()

        customer_id = session["customer_id"]
        cur = g.conn.execute(text(f"""SELECT reservation_id 
                                  FROM reservation 
                                  WHERE customer_id = {customer_id}""")
        )
        res = cur.fetchone()
        cur.close()
        reservation_id = res[0] if res else "NULL"

        insert_order_query = f"""
        Insert into dining_order (order_id, total_price, status, placed_at, reservation_id)
        VALUES ({new_id}, {total_cost}, TRUE, current_timestamp, {reservation_id})
        """
        cursor2 = g.conn.execute(text(insert_order_query))
        cursor2.close()

        c = g.conn.execute(text("SELECT COALESCE(MAX(orderline_id), 0) + 1 FROM orderline"))
        line_no = c.fetchone()[0]
        c.close()

        for dish_id, quantity in quantity_for_id.items():
            unit_price = price_for_id[dish_id]
            insert_line_query = f"""
            Insert into orderline (orderline_id, order_id, dish_id, quantity, unit_price)
            VALUES ({line_no}, {new_id}, {dish_id}, {quantity},{unit_price})
            """
            cursor3 = g.conn.execute(text(insert_line_query))
            cursor3.close()
            line_no += 1
        
        g.conn.commit()

        return redirect("/order_summary/" + str(new_id))
    # GET request - show menu items for ordering
    select_query = "SELECT dish_id, name, category, price FROM menu_item ORDER BY name ASC"
    cursor4 = g.conn.execute(text(select_query))
    dishes = [{"dish_id": r[0], "name": r[1], "category": r[2], "price": r[3]} for r in cursor4]
    cursor4.close()
    return render_template("order.html", dishes=dishes)


    
@app.route("/order_summary/<int:order_id>")
def order_summary(order_id):
    cursor = g.conn.execute(text(f"""
                                 SELECT total_price
                                 FROM dining_order
                                 WHERE order_id = {order_id}
                                 """))
    result = cursor.fetchone()
    cursor.close()
    if not result:
        abort(404)
    total_price = result[0]
    context = dict(order_id=order_id, total_price=total_price)
    return render_template("order_summary.html", **context)


#
# This is an example of a different path.  You can see it at:
#
#     localhost:8111/another
#
# Notice that the function name is another() rather than index()
# The functions for each app.route need to have different names
#
@app.route("/another")
def another():
    return render_template("another.html")


# Example of adding new data to the database
@app.route("/add", methods=["POST"])
def add():
    # accessing form inputs from user
    name = request.form["name"]

    # passing params in for each variable into query
    params = {}
    params["new_name"] = name
    g.conn.execute(text("INSERT INTO test(name) VALUES (:new_name)"), params)
    g.conn.commit()
    return redirect("/")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":

        customer_id = request.form["user_id"]
        password = request.form["password"]
        checkQuery = "Select * From Credentials where customer_id =:customer_id"
        cursor = g.conn.execute(text(checkQuery), {"customer_id": customer_id})
        user = cursor.fetchone()
        print(user)
        if user and pbkdf2_sha256.verify(password, user[0]):
            session["customer_id"] = customer_id
            nextPage = request.args.get("next", "/")
            return redirect(nextPage)

        else:
            return render_template("login.html", error="Invalid user ID or password")

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        customer_id = request.form["user_id"]
        password = request.form["password"]

        checkQuery = "Select * From customer Where customer_id = :customer_id"

        cursor = g.conn.execute(text(checkQuery), {"customer_id": customer_id})
        user = cursor.fetchone()
        cursor.close()

        if not user:
            # User DNE in customer table
            return render_template(
                "register.html", error="User ID not found. Contact admin."
            )

        # Hash
        password_hash = pbkdf2_sha256.hash(password)

        # values(:customer_id, :password_hash) doesnt work bc column name is wrong
        query = """
        Insert Into Credentials (customer_id,password)
        values(:customer_id, :password)
        On Conflict(customer_id) Do Nothing
        Returning customer_id
        """
        cursor = g.conn.execute(
            text(query), {"customer_id": customer_id, "password": password_hash}
        )
        result = cursor.fetchone()
        if not result:
            return render_template(
                "register.html",
                error="User already registered password. Contact admin.",
            )

        else:
            # chose to put commit here bc if res is false then nothing needs to be commited anyways
            g.conn.commit()
            return redirect("/login")

    return render_template("register.html")


if __name__ == "__main__":
    import click

    @click.command()
    @click.option("--debug", is_flag=True)
    @click.option("--threaded", is_flag=True)
    @click.argument("HOST", default="0.0.0.0")
    @click.argument("PORT", default=8111, type=int)
    def run(debug, threaded, host, port):
        """
        This function handles command line parameters.
        Run the server using:

                python server.py

        Show the help text using:

                python server.py --help

        """

        HOST, PORT = host, port
        print("running on %s:%d" % (HOST, PORT))
        app.run(host=HOST, port=PORT, debug=debug, threaded=threaded)


run()
