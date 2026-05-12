# File: test_streamlit.py
import streamlit as st
import pandas as pd
from Solution import *
from Business.Customer import Customer
import psycopg2

DB_PARAMS = {
    "dbname": "cs236363",
    "user": "adan",
    "password": "adan1221",
    "host": "localhost",
    "port": 5432
}


def main():
    st.title("Yummify")

    if "db_initialized" not in st.session_state:
        st.session_state.db_initialized = False

    if st.button("Initialize Database (Drop/Create)"):
        drop_tables()
        create_tables()
        st.session_state.db_initialized = True
        st.success("Database initialized!")

    if not st.session_state.db_initialized:
        st.warning("Please initialize the database first.")
        return

    action = st.selectbox("Choose Action", [
        "Add Customer",
        "Add Dish",
        "Add Order",
        "Place Order",
        "Add Dish to Order",
        "Visualize Tables",
        "Total Price of Every Order",
        "Max Avg Spending",
        "Dishes ordered"
    ])

    if action == "Add Customer":
        with st.form("Add Customer"):
            cust_id = st.number_input("Customer ID", min_value=1, step=1, format="%d")
            name = st.text_input("Full Name")
            age = st.number_input("Age", min_value=0, step=1, format="%d")
            phone = st.text_input("Phone (10 digits)")
            submitted = st.form_submit_button("Add Customer")
            if submitted:
                result = add_customer(Customer(cust_id, name, age, phone))
                if result == ReturnValue.OK:
                    st.success("Customer added successfully.")
                elif result == ReturnValue.ALREADY_EXISTS:
                    st.warning("Customer already exists.")
                elif result == ReturnValue.BAD_PARAMS:
                    st.error("Invalid input. Make sure all fields are valid (including a 10-digit phone number).")
                else:
                    st.error("An unexpected error occurred.")

    elif action == "Add Dish":
        with st.form("Add Dish"):
            dish_id = st.number_input("Dish ID", min_value=1, step=1, format="%d")
            name = st.text_input("Dish Name")
            price = st.number_input("Price", min_value=0.0, step=0.5, format="%.2f")
            is_active = st.checkbox("Is Active", value=True)
            submitted = st.form_submit_button("Add Dish")
            if submitted:
                result = add_dish(Dish(dish_id, name, price, is_active))
                st.success(f"Result: {result}")

    elif action == "Add Order":
        with st.form("Add Order"):
            order_id = st.number_input("Order ID", min_value=1, step=1, format="%d")
            date = st.date_input("Order Date")
            time = st.time_input("Order Time")
            delivery_fee = st.number_input("Delivery Fee", min_value=0.0, step=0.5, format="%.2f")
            delivery_address = st.text_input("Delivery Address")
            submitted = st.form_submit_button("Add Order")
            if submitted:
                dt = datetime.combine(date, time)
                result = add_order(Order(order_id, dt, delivery_fee, delivery_address))
                st.success(f"Result: {result}")

    elif action == "Place Order":
        with st.form("Place Order"):
            cust_id = st.number_input("Customer ID", min_value=1, step=1, format="%d")
            order_id = st.number_input("Order ID", min_value=1, step=1, format="%d")
            submitted = st.form_submit_button("Place Order")
            if submitted:
                result = customer_placed_order(cust_id, order_id)
                st.success(f"Result: {result}")

    elif action == "Add Dish to Order":
        with st.form("Add Dish to Order"):
            order_id = st.number_input("Order ID", min_value=1, step=1, format="%d")
            dish_id = st.number_input("Dish ID", min_value=1, step=1, format="%d")
            amount = st.number_input("Amount", min_value=1, step=1, format="%d")
            submitted = st.form_submit_button("Add Dish")
            if submitted:
                result = order_contains_dish(order_id, dish_id, amount)
                st.success(f"Result: {result}")

    elif action == "Visualize Tables":
        for name in ["Customer", "Dish", "Orders", "OrderDish", "CustomerPlacedOrder"]:
            st.markdown(f"### 📋 {name} Table")
            try:
                rows, res = Connector.DBConnector().execute(sql.SQL(f"SELECT * FROM {name}"))
                if res.isEmpty():
                    st.info(f"No data found in {name}.")
                else:
                    st.dataframe(pd.DataFrame(res.rows, columns=res.cols_header), use_container_width=True)
            except Exception as e:
                st.error(f"Error fetching {name}: {e}")

    elif action == "Total Price of Every Order":

        try:

            rows, res = Connector.DBConnector().execute(sql.SQL("SELECT order_id, delivery_fee FROM Orders"))

            if res.isEmpty():

                st.info("No orders found.")

            else:

                st.markdown("### 💰 Total Prices for Orders")

                total_data = []

                for row in res:
                    oid = row['order_id']

                    delivery_fee = float(row['delivery_fee'])

                    total_price = get_order_total_price(oid)

                    dishes_cost = round(total_price - delivery_fee, 2)

                    total_data.append({

                        "Order ID": oid,

                        "Dish Cost (₪)": dishes_cost,

                        "Delivery Fee (₪)": round(delivery_fee, 2),

                        "Total Price (₪)": round(total_price, 2)

                    })

                st.dataframe(pd.DataFrame(total_data), use_container_width=True)

        except Exception as e:

            st.error(f"Error: {e}")

    elif action == "Max Avg Spending":
        try:

            ids = get_customers_spent_max_avg_amount_money()

            if not ids:

                st.info("No data found.")

            else:

                st.markdown("### 🧾 Customers with Max Avg Spending")

                data = []

                for id in ids:
                    cust = get_customer(id)

                    data.append({"Customer ID": id, "Full Name": cust.get_full_name()})

                st.dataframe(pd.DataFrame(data), use_container_width=True)

        except Exception as e:

            st.error(f"Error: {e}")

    elif action == "Dishes ordered":

        try:

            rows, res = Connector.DBConnector().execute(sql.SQL("SELECT DISTINCT dish_id FROM OrderDish"))

            if res.isEmpty():

                st.info("No dishes were ordered.")

            else:

                st.markdown("### 🍽️ Dishes That Were Ordered")

                dish_data = []

                for row in res:
                    dish = get_dish(row['dish_id'])

                    dish_data.append({"Dish ID": dish.get_dish_id(), "Name": dish.get_name()})

                st.dataframe(pd.DataFrame(dish_data), use_container_width=True)

        except Exception as e:

            st.error(f"Error: {e}")

if __name__ == "__main__":
    main()
