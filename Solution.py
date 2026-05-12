from typing import List, Tuple
from psycopg2 import sql
from datetime import date, datetime
import Utility.DBConnector as Connector
from Utility.ReturnValue import ReturnValue
from Utility.Exceptions import DatabaseException
from Business.Customer import Customer, BadCustomer
from Business.Order import Order, BadOrder
from Business.Dish import Dish, BadDish
from Business.OrderDish import OrderDish

from Utility.DBConnector import ResultSet
from Utility.ReturnValue import ReturnValue

# helper functions:
def executeQuery(query: sql.SQL) -> Tuple[ReturnValue, int, Connector.ResultSet]:
    ret_val = ReturnValue.OK
    affected_rows_num = 0
    result = None
    conn = Connector.DBConnector()

    try:
        affected_rows_num, result = conn.execute(query)
        # conn.commit() # idk if this is needed
    except DatabaseException.NOT_NULL_VIOLATION:
        ret_val = ReturnValue.BAD_PARAMS
    except DatabaseException.CHECK_VIOLATION:
        ret_val = ReturnValue.BAD_PARAMS
    except DatabaseException.FOREIGN_KEY_VIOLATION:
        ret_val = ReturnValue.NOT_EXISTS
    except DatabaseException.UNIQUE_VIOLATION:
        ret_val = ReturnValue.ALREADY_EXISTS
    except (
        DatabaseException.ConnectionInvalid,
        DatabaseException.UNKNOWN_ERROR,
        DatabaseException.database_ini_ERROR,
    ):
        ret_val = ReturnValue.ERROR
    except Exception as e:
        print("Query caused exception:", query)
        print("Exception:", e)
        ret_val = ReturnValue.ERROR

    finally:
        conn.close()

    return ret_val, affected_rows_num, result

def executeQueryWithNotExist(query: sql.SQL)-> Tuple[ReturnValue, int, Connector.ResultSet]:
    ret_val, num_aff, res = executeQuery(query)
    if ret_val == ReturnValue.OK and num_aff == 0:
        return ReturnValue.NOT_EXISTS, 0, res
    return ret_val, num_aff, res


# ---------------------------------- CRUD API: ----------------------------------
# Basic database functions

# create_tables queries:
customerTable = '''
CREATE TABLE Customer(
cust_id INTEGER NOT NULL,
full_name TEXT NOT NULL,
age INTEGER NOT NULL,
phone TEXT NOT NULL,
PRIMARY KEY (cust_id),
CHECK (cust_id > 0),
CHECK (age >= 18),
CHECK (age <= 120),
CHECK (LENGTH(phone) = 10)
)
'''

# check if WITHOUT is legal in TIMESTAMP and check the (0)
orderTable = '''
CREATE TABLE Orders(
order_id INTEGER NOT NULL,
date TIMESTAMP(0) WITHOUT TIME ZONE NOT NULL,
delivery_fee DECIMAL NOT NULL,
delivery_address TEXT NOT NULL,
PRIMARY KEY (order_id),
CHECK (order_id > 0),
CHECK (delivery_fee >= 0),
CHECK (LENGTH(delivery_address) >= 5)
)
'''

dishTable = '''
CREATE TABLE Dish(
dish_id INTEGER NOT NULL,
name TEXT NOT NULL,
price DECIMAL NOT NULL,
is_active BOOLEAN NOT NULL,
PRIMARY KEY (dish_id),
CHECK (dish_id > 0),
CHECK (price > 0),
CHECK (LENGTH(name) >= 4)
)
'''

orderDishTable = '''
CREATE TABLE OrderDish (
    order_id INTEGER NOT NULL,
    dish_id INTEGER NOT NULL,
    amount INTEGER NOT NULL CHECK (amount >= 0),
    price DECIMAL NOT NULL CHECK (price > 0),
    PRIMARY KEY (order_id, dish_id),
    FOREIGN KEY (order_id) REFERENCES Orders(order_id) ON DELETE CASCADE,
    FOREIGN KEY (dish_id) REFERENCES Dish(dish_id) ON DELETE CASCADE
)
'''
# validDishOrderView = '''
# CREATE VIEW ValidDishOrder AS
# SELECT D.dish_id, D.price, OD.order_id
# FROM Dish D
# JOIN OrderDish OD ON D.dish_id = OD.dish_id
# WHERE D.is_active = TRUE
# '''



customerPlacedOrderTable = '''
CREATE TABLE CustomerPlacedOrder(
cust_id INTEGER NOT NULL,
order_id INTEGER NOT NULL,
PRIMARY KEY (order_id),
FOREIGN KEY (cust_id) REFERENCES Customer(cust_id) ON DELETE CASCADE,
FOREIGN KEY (order_id) REFERENCES Orders(order_id) ON DELETE CASCADE
)
'''

customerRatingDishTable = '''
CREATE TABLE CustomerRatingDish (
    cust_id INTEGER NOT NULL,
    dish_id INTEGER NOT NULL,
    rating INTEGER NOT NULL,
    PRIMARY KEY (cust_id, dish_id),
    FOREIGN KEY (cust_id) REFERENCES Customer(cust_id) ON DELETE CASCADE,
    FOREIGN KEY (dish_id) REFERENCES Dish(dish_id)
)
'''

OrderTotPriceView = '''
CREATE VIEW OrderTotPrice AS
SELECT 
    O.order_id,
    COALESCE(SUM(OD.price * OD.amount), 0) AS total,
    O.delivery_fee,
    CPO.cust_id
FROM Orders O
LEFT JOIN OrderDish OD ON O.order_id = OD.order_id
LEFT JOIN CustomerPlacedOrder CPO ON O.order_id = CPO.order_id
GROUP BY O.order_id, O.delivery_fee, CPO.cust_id
'''

topRatedDishesView = """
CREATE VIEW TopRatedDishesView AS
SELECT dish_id
FROM (
    SELECT D.dish_id,
           COALESCE((
               SELECT AVG(CRD.rating)
               FROM CustomerRatingDish CRD
               WHERE CRD.dish_id = D.dish_id
           ), 3) AS avg_rating
    FROM Dish D
) AS DishRatings
ORDER BY avg_rating DESC, dish_id ASC
LIMIT 5
"""

lowestRatedDishesView = """
CREATE VIEW LowestRatedDishesView AS
SELECT dish_id
FROM (
    SELECT D.dish_id,
           COALESCE((
               SELECT AVG(CRD.rating)
               FROM CustomerRatingDish CRD
               WHERE CRD.dish_id = D.dish_id
           ), 3) AS avg_rating
    FROM Dish D
) AS DishRatings
ORDER BY avg_rating ASC, dish_id ASC
LIMIT 5
"""

tables = [customerTable, orderTable, dishTable, customerPlacedOrderTable, orderDishTable, customerRatingDishTable]
views = [OrderTotPriceView, topRatedDishesView, lowestRatedDishesView]

tableNames = ['Customer', 'Orders', 'Dish', 'OrderDish', 'CustomerPlacedOrder', 'CustomerRatingDish']
viewNames = [ 'OrderTotPrice', 'TopRatedDishesView', 'LowestRatedDishesView']


# create tables was supposed to return None, so removed the returns (kept the prints for debugging purposes)
def create_tables() -> None:
    conn = None
    try:
        conn = Connector.DBConnector()
        for tbl in tables:
            conn.execute(sql.SQL(tbl)) # Adan: added sql.SQL converstion for safety
        for v in views:
            conn.execute(sql.SQL(v)) 
    except DatabaseException.ConnectionInvalid as e:
        print(e)
    except DatabaseException.NOT_NULL_VIOLATION as e:
        print(e)
    except DatabaseException.CHECK_VIOLATION as e:
        print(e)
    except DatabaseException.UNIQUE_VIOLATION as e:
        print(e)
    except DatabaseException.FOREIGN_KEY_VIOLATION as e:
        print(e)
    except Exception as e:
        print(e)
    finally:
        # will happen any way after try termination or exception handling
        conn.close()


# create tables was supposed to return None, so removed the returns (kept the prints for debugging purposes)
def clear_tables() -> None:
    conn = None
    try:
        conn = Connector.DBConnector()
        
        for tbl in tableNames:
            cur_query = f"DELETE FROM {tbl}"
            conn.execute(sql.SQL(cur_query))

    except DatabaseException.ConnectionInvalid as e:
        print(e)
    except DatabaseException.NOT_NULL_VIOLATION as e:
        print(e)
    except DatabaseException.CHECK_VIOLATION as e:
        print(e)
    except DatabaseException.UNIQUE_VIOLATION as e:
        print(e)
    except DatabaseException.FOREIGN_KEY_VIOLATION as e:
        print(e)
    except Exception as e:
        print(e)
    finally:
        # will happen any way after try termination or exception handling
        conn.close()


# create tables was supposed to return None, so removed the returns (kept the prints for debugging purposes)
def drop_tables() -> None:
    conn = None
    try:
        conn = Connector.DBConnector()
        
        for v in viewNames:
            cur_query = f"DROP VIEW IF EXISTS {v}"
            conn.execute(sql.SQL(cur_query))
        
        for tbl in tableNames:
            cur_query = f"DROP TABLE IF EXISTS {tbl} CASCADE"
            conn.execute(sql.SQL(cur_query))

    except DatabaseException.ConnectionInvalid as e:
        print(e)
    except DatabaseException.NOT_NULL_VIOLATION as e:
        print(e)
    except DatabaseException.CHECK_VIOLATION as e:
        print(e)
    except DatabaseException.UNIQUE_VIOLATION as e:
        print(e)
    except DatabaseException.FOREIGN_KEY_VIOLATION as e:
        print(e)
    except Exception as e:
        print(e)
    finally:
        # will happen any way after try termination or exception handling
        conn.close()
    

# CRUD API

# for the folloing functions, i have changed the format, apparently that format gives an error bc it is not static idk
# for further understanding see AddUser in Example.py
def add_customer(customer: Customer) -> ReturnValue:
    q_sql = sql.SQL("""
        INSERT INTO Customer(cust_id, full_name, age, phone)
        VALUES({cust_id}, {full_name}, {age}, {phone})
    """).format(
        cust_id=sql.Literal(customer.get_cust_id()),
        full_name=sql.Literal(customer.get_full_name()),
        age=sql.Literal(customer.get_age()),
        phone=sql.Literal(customer.get_phone())
    )

    ret_val, aff_rows, res = executeQuery(q_sql)
    return ret_val

def get_customer(customer_id: int) -> Customer:
    q_sql = sql.SQL(
        "SELECT cust_id, full_name, age, phone FROM Customer WHERE cust_id = {customer_id}"
    ).format(customer_id=sql.Literal(customer_id))

    ret_val, num_aff, res = executeQueryWithNotExist(q_sql)
    if ret_val == ReturnValue.OK:
        row = res[0]
        return Customer(
            cust_id=row['cust_id'],
            full_name=row['full_name'],
            age=row['age'],
            phone=row['phone']
        )
    return BadCustomer()


def delete_customer(customer_id: int) -> ReturnValue:
    q_sql = sql.SQL(
    "DELETE FROM Customer WHERE cust_id = {customer_id}"
    ).format(customer_id = sql.Literal(customer_id))

    ret_val, num_aff, res = executeQueryWithNotExist(q_sql)
    return ret_val


def add_order(order: Order) -> ReturnValue:
    # Remove microseconds and keep datetime as object
    # order_date = order.get_datetime().replace(microsecond=0)
    order_date = order.get_datetime()
    if order_date is None:
        return ReturnValue.BAD_PARAMS
    order_date = order_date.replace(microsecond=0)

    # Compose query safely
    q_sql = sql.SQL("""
        INSERT INTO Orders(order_id, date, delivery_fee, delivery_address)
        VALUES ({order_id}, {order_date}, {delivery_fee}, {delivery_address})
    """).format(
        order_id=sql.Literal(order.get_order_id()),
        order_date=sql.Literal(order_date),
        delivery_fee=sql.Literal(order.get_delivery_fee()),
        delivery_address=sql.Literal(order.get_delivery_address())
    )

    ret_val, aff_rows, res = executeQuery(q_sql)
    return ret_val


def get_order(order_id: int) -> Order:
    q_sql = sql.SQL(
        "SELECT order_id, date, delivery_fee, delivery_address FROM Orders WHERE order_id = {order_id}"
    ).format(order_id=sql.Literal(order_id))

    ret_val, num_aff, res = executeQueryWithNotExist(q_sql)

    if ret_val == ReturnValue.OK:
        row = res[0]
        return Order(
            order_id=row['order_id'],
            date=row['date'],
            delivery_fee=row['delivery_fee'],
            delivery_address=row['delivery_address']
        )

    return BadOrder()


def delete_order(order_id: int) -> ReturnValue:
    q_sql = sql.SQL(
    "DELETE FROM Orders WHERE order_id = {order_id}"
    ).format(order_id = sql.Literal(order_id))

    ret_val, num_aff, res = executeQueryWithNotExist(q_sql)
    return ret_val


def add_dish(dish: Dish) -> ReturnValue:
    q_sql = sql.SQL("""
        INSERT INTO Dish(dish_id, name, price, is_active)
        VALUES({dish_id}, {dish_name}, {dish_price}, {dish_is_active})
    """).format(
        dish_id=sql.Literal(dish.get_dish_id()),
        dish_name=sql.Literal(dish.get_name()),
        dish_price=sql.Literal(dish.get_price()),
        dish_is_active=sql.Literal(dish.get_is_active())
    )

    ret_val, aff_rows, res = executeQuery(q_sql)
    return ret_val


def get_dish(dish_id: int) -> Dish:
    q_sql = sql.SQL(
        "SELECT dish_id, name, price, is_active FROM Dish WHERE dish_id = {dish_id}"
    ).format(dish_id=sql.Literal(dish_id))

    ret_val, num_aff, res = executeQueryWithNotExist(q_sql)

    if ret_val == ReturnValue.OK:
        row = res[0]
        return Dish(
            dish_id=row['dish_id'],
            name=row['name'],
            price=row['price'],
            is_active=row['is_active']
        )
    return BadDish()


def update_dish_price(dish_id: int, price: float) -> ReturnValue:
    if price <= 0:
        return ReturnValue.BAD_PARAMS

    q_sql = sql.SQL(
        "UPDATE Dish SET price = {price} WHERE dish_id = {dish_id} AND is_active = True"
    ).format(
        price=sql.Literal(price),
        dish_id=sql.Literal(dish_id)
    )

    ret_val, num_aff, res = executeQueryWithNotExist(q_sql)
    return ret_val


def update_dish_active_status(dish_id: int, is_active: bool) -> ReturnValue:
    q_sql = sql.SQL(
        "UPDATE Dish SET is_active = {is_active} WHERE dish_id = {dish_id}"
    ).format(
        is_active=sql.Literal(is_active),
        dish_id=sql.Literal(dish_id)
    )
    ret_val, num_aff, res = executeQueryWithNotExist(q_sql)
    return ret_val


def get_customer_that_placed_order(order_id: int) -> Customer:
    # search CustomerPlacedOrder for the (customer,order) duo
    # then search Customer for the customer with said id (if found)
    # basically select from customers (select from placedOrders)
    q_sql = sql.SQL(
        "SELECT * FROM Customer WHERE cust_id = (SELECT cust_id FROM CustomerPlacedOrder WHERE order_id = {order_id})"
    ).format(order_id=sql.Literal(order_id))
    
    ret_val, num_aff, res = executeQueryWithNotExist(q_sql)
    if ret_val == ReturnValue.OK:
        row = res[0]
        return Customer(
            cust_id=row['cust_id'],
            full_name=row['full_name'],
            age=row['age'],
            phone=row['phone']
        )
    return BadCustomer()


def order_does_not_contain_dish(order_id: int, dish_id: int) -> ReturnValue:
    q_sql = sql.SQL("""
        DELETE FROM OrderDish
        WHERE order_id = {oid} AND dish_id = {did}
    """).format(
        oid=sql.Literal(order_id),
        did=sql.Literal(dish_id)
    )

    ret_val, rows_deleted, _ = executeQueryWithNotExist(q_sql)
    return ret_val


def get_all_order_items(order_id: int) -> List[OrderDish]:
    conn = None
    try:
        conn = Connector.DBConnector()

        q_items = sql.SQL("""
            SELECT dish_id, amount, price
            FROM OrderDish
            WHERE order_id = {oid}
            ORDER BY dish_id ASC
        """).format(oid=sql.Literal(order_id))

        rows, result = conn.execute(q_items)
        if rows == 0:
            return []

        return [OrderDish(dish_id=row['dish_id'], amount=row['amount'], price=row['price']) for row in result]

    except DatabaseException.ConnectionInvalid:
        return []
    except DatabaseException.FOREIGN_KEY_VIOLATION:
        return []
    except Exception as e:
        print(e)
        return []
    finally:
        if conn:
            conn.close()


def customer_rated_dish(cust_id: int, dish_id: int, rating: int) -> ReturnValue:
    if rating <= 0 or rating > 5:
        return ReturnValue.BAD_PARAMS
    
    q_sql = sql.SQL("""
        INSERT INTO CustomerRatingDish(cust_id, dish_id, rating)
        VALUES({cust_id}, {dish_id}, {rating})
    """).format(
        cust_id=sql.Literal(cust_id),
        dish_id=sql.Literal(dish_id),
        rating=sql.Literal(rating),
    )

    ret_val, aff_rows, res = executeQuery(q_sql)
    return ret_val


def customer_deleted_rating_on_dish(cust_id: int, dish_id: int) -> ReturnValue:
    q_sql = sql.SQL("""
        DELETE FROM CustomerRatingDish
        WHERE cust_id = {cust_id} AND dish_id = {dish_id}
    """).format(
        cust_id=sql.Literal(cust_id),
        dish_id=sql.Literal(dish_id)
    )

    ret_val, affected_rows, res = executeQueryWithNotExist(q_sql)
    return ret_val


def get_all_customer_ratings(cust_id: int) -> List[Tuple[int, int]]:
    q_sql = sql.SQL("""
        SELECT dish_id, rating
        FROM CustomerRatingDish
        WHERE cust_id = {cust_id}
        ORDER BY dish_id ASC
    """).format(
        cust_id=sql.Literal(cust_id)
    )

    ret_val, row_count, res = executeQueryWithNotExist(q_sql)

    if ret_val != ReturnValue.OK or row_count == 0:
        return []

    return [(row['dish_id'], row['rating']) for row in res]

# ---------------------------------- BASIC API: ----------------------------------

# Basic API

def get_order_total_price(order_id: int) -> float:
    q_sql = sql.SQL("""
        SELECT total + delivery_fee AS pay
        FROM OrderTotPrice
        WHERE order_id = {order_id}
    """).format(order_id=sql.Literal(order_id))

    ret_val, aff_num, res = executeQuery(q_sql)

    if ret_val != ReturnValue.OK or res.isEmpty():
        return 0.0

    return float(res[0]['pay'])

def get_customers_spent_max_avg_amount_money() -> List[int]:
    q_sql = sql.SQL("""
        SELECT cust_id
        FROM OrderTotPrice
        WHERE cust_id IS NOT NULL
        GROUP BY cust_id
        HAVING AVG(total + delivery_fee) = (
            SELECT MAX(avg_spent)
            FROM (
                SELECT cust_id, AVG(total + delivery_fee) AS avg_spent
                FROM OrderTotPrice
                WHERE cust_id IS NOT NULL
                GROUP BY cust_id
            ) AS averages
        )
        ORDER BY cust_id ASC
    """)

    ret_val, aff_num, res = executeQuery(q_sql)
    if ret_val != ReturnValue.OK or res.isEmpty():
        return []

    return [row['cust_id'] for row in res]


def get_most_ordered_dish_in_period(start: datetime, end: datetime) -> Dish:  
    q_sql = sql.SQL("""
        SELECT dish_id
        FROM OrderDish
        WHERE order_id IN (
            SELECT order_id
            FROM Orders
            WHERE date >= {start} AND date <= {end}
        )
        GROUP BY dish_id
        ORDER BY SUM(amount) DESC, dish_id ASC
        LIMIT 1
    """).format(
        start=sql.Literal(start),
        end=sql.Literal(end)
    )

    ret_val, row_count, res = executeQuery(q_sql)

    if ret_val != ReturnValue.OK or res.isEmpty():
        return BadDish()

    top_dish_id = res[0]['dish_id']
    return get_dish(top_dish_id)


def did_customer_order_top_rated_dishes(cust_id: int) -> bool:
    q_sql = sql.SQL("""
        SELECT EXISTS (
            SELECT 1
            FROM OrderDish
            WHERE dish_id IN (SELECT dish_id FROM TopRatedDishesView)
              AND order_id IN (
                  SELECT order_id
                  FROM CustomerPlacedOrder
                  WHERE cust_id = {cust_id}
              )
        )
    """).format(cust_id=sql.Literal(cust_id))

    ret_val, row_count, res = executeQuery(q_sql)

    if ret_val != ReturnValue.OK or res.isEmpty():
        return False

    return res[0]['exists']

# ---------------------------------- ADVANCED API: ----------------------------------

# Advanced API

def get_customers_rated_but_not_ordered() -> List[int]:
    q_sql = sql.SQL("""
        SELECT DISTINCT CRD.cust_id
        FROM CustomerRatingDish CRD
        WHERE CRD.rating < 3
          AND CRD.dish_id IN (SELECT dish_id FROM LowestRatedDishesView)
          AND NOT EXISTS (
              SELECT 1
              FROM OrderDish
              WHERE dish_id = CRD.dish_id
                AND order_id IN (
                    SELECT order_id
                    FROM CustomerPlacedOrder
                    WHERE cust_id = CRD.cust_id
                )
          )
        ORDER BY CRD.cust_id ASC
    """)

    ret_val, row_count, res = executeQuery(q_sql)
    if ret_val != ReturnValue.OK or res.isEmpty():
        return []

    return [row['cust_id'] for row in res]

def get_cumulative_profit_per_month(year: int) -> List[Tuple[int, float]]:
    q_sql = sql.SQL("""
        SELECT coordinate.j AS month, COALESCE(SUM(total), 0) AS val
        FROM (
            SELECT * FROM (
                SELECT 1 AS i UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL
                SELECT 4 UNION ALL SELECT 5 UNION ALL SELECT 6 UNION ALL
                SELECT 7 UNION ALL SELECT 8 UNION ALL SELECT 9 UNION ALL
                SELECT 10 UNION ALL SELECT 11 UNION ALL SELECT 12
            ), (
                SELECT 1 AS j UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL
                SELECT 4 UNION ALL SELECT 5 UNION ALL SELECT 6 UNION ALL
                SELECT 7 UNION ALL SELECT 8 UNION ALL SELECT 9 UNION ALL
                SELECT 10 UNION ALL SELECT 11 UNION ALL SELECT 12
            )
            WHERE i <= j
        ) AS coordinate
        LEFT JOIN (
            SELECT OTP.order_id, (OTP.total + OTP.delivery_fee) AS total,
                   EXTRACT(MONTH FROM O.date) AS month
            FROM OrderTotPrice OTP
            JOIN Orders O ON OTP.order_id = O.order_id
            WHERE EXTRACT(YEAR FROM O.date) = {year}
        ) AS OrderMonth ON coordinate.i = OrderMonth.month
        GROUP BY coordinate.j
        ORDER BY coordinate.j DESC
    """).format(year=sql.Literal(year))

    ret_val, _, res = executeQuery(q_sql)
    if ret_val != ReturnValue.OK or res.isEmpty():
        return []

    return [(row['month'], float(row['val'])) for row in res]


# returned wrong output in test, asked chat to fix it
def get_potential_dish_recommendations(cust_id: int) -> List[int]:
    q_sql = sql.SQL("""
        WITH RECURSIVE SimilarCustomers AS (
            -- Base case: Customers who rated the same dishes as cust_id with rating >= 4
            SELECT DISTINCT c2.cust_id
            FROM CustomerRatingDish c1
            JOIN CustomerRatingDish c2 ON c1.dish_id = c2.dish_id
            WHERE c1.cust_id = {cust_id}
              AND c2.cust_id != {cust_id}
              AND c1.rating >= 4
              AND c2.rating >= 4
            UNION
            -- Recursive case: Customers who rated the same dishes as similar customers with rating >= 4
            SELECT DISTINCT c2.cust_id
            FROM SimilarCustomers sc
            JOIN CustomerRatingDish c1 ON c1.cust_id = sc.cust_id
            JOIN CustomerRatingDish c2 ON c1.dish_id = c2.dish_id
            WHERE c2.cust_id != {cust_id}
              AND c1.rating >= 4
              AND c2.rating >= 4
        ),
        RecommendedDishes AS (
            -- Dishes rated >= 4 by similar customers
            SELECT DISTINCT crd.dish_id
            FROM CustomerRatingDish crd
            WHERE crd.cust_id IN (SELECT cust_id FROM SimilarCustomers)
              AND crd.rating >= 4
        ),
        AlreadyTried AS (
            -- Dishes the input customer has rated or ordered
            SELECT dish_id FROM CustomerRatingDish WHERE cust_id = {cust_id}
            UNION
            SELECT od.dish_id
            FROM OrderDish od
            JOIN CustomerPlacedOrder cpo ON od.order_id = cpo.order_id
            WHERE cpo.cust_id = {cust_id}
        )
        SELECT rd.dish_id
        FROM RecommendedDishes rd
        LEFT JOIN AlreadyTried at ON rd.dish_id = at.dish_id
        WHERE at.dish_id IS NULL
        ORDER BY rd.dish_id
    """).format(cust_id=sql.Literal(cust_id))

    ret_val, _, res = executeQuery(q_sql)
    
    if ret_val != ReturnValue.OK:
        return []

    return [row['dish_id'] for row in res]




# from grok

def customer_placed_order(customer_id: int, order_id: int) -> ReturnValue:
    q_sql = sql.SQL("""
        INSERT INTO CustomerPlacedOrder(cust_id, order_id)
        SELECT {cust_id}, {order_id}
        FROM Customer c, Orders o
        WHERE c.cust_id = {cust_id}
          AND o.order_id = {order_id}
    """).format(
        cust_id=sql.Literal(customer_id),
        order_id=sql.Literal(order_id)
    )

    ret_val, aff_rows, res = executeQueryWithNotExist(q_sql)
    return ret_val

def order_contains_dish(order_id: int, dish_id: int, amount: int) -> ReturnValue:
    if amount < 0:
        return ReturnValue.BAD_PARAMS

    q_sql = sql.SQL("""
        INSERT INTO OrderDish(order_id, dish_id, amount, price)
        SELECT {oid}, {did}, {amt}, price
        FROM Dish
        WHERE dish_id = {did} AND is_active = TRUE
    """).format(
        oid=sql.Literal(order_id),
        did=sql.Literal(dish_id),
        amt=sql.Literal(amount)
    )

    # This now correctly handles NOT_EXISTS if 0 rows inserted
    return executeQueryWithNotExist(q_sql)[0]



def get_non_worth_price_increase() -> List[int]:
    q_sql = sql.SQL("""
        WITH DishPrices AS (
            SELECT dish_id, price, AVG(amount) * price AS profit
            FROM OrderDish
            GROUP BY dish_id, price
        )
        SELECT DISTINCT current.dish_id
        FROM DishPrices current
        JOIN DishPrices past ON current.dish_id = past.dish_id 
            AND past.price < current.price
        JOIN Dish d ON current.dish_id = d.dish_id
        WHERE d.is_active = TRUE
          AND current.profit < past.profit
        ORDER BY current.dish_id
    """)

    ret_val, _, res = executeQuery(q_sql)
    if ret_val != ReturnValue.OK or res.isEmpty():
        return []
    return [row['dish_id'] for row in res]