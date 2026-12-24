CREATE TABLE departments (id INT PRIMARY KEY, name TEXT);
CREATE TABLE employees (
  id INT PRIMARY KEY, name TEXT, email TEXT, salary INT,
  dept_id INT, manager_id INT, hired_on DATE
);

INSERT INTO departments VALUES
  (1,'Engineering'), (2,'Sales'), (3,'HR'), (4,'Legal');

INSERT INTO employees VALUES
  (1,'Asha','asha@example.com',180000,1,NULL,'2019-03-01'),
  (2,'Bilal','bilal@example.com',120000,1,1,'2020-06-15'),
  (3,'Chitra','chitra@example.com',130000,1,2,'2021-01-10'),
  (4,'Dev','dev@example.com',95000,1,2,'2021-09-05'),
  (5,'Esha','esha@example.com',95000,1,2,'2022-02-20'),
  (6,'Farhan','farhan@example.com',70000,1,2,'2022-11-11'),
  (7,'Gita','gita@example.com',110000,2,1,'2020-04-04'),
  (8,'Harsh','harsh@example.com',48000,2,7,'2023-07-19'),
  (10,'Anil','anil@example.com',52000,2,7,CURRENT_DATE - 60),
  (11,'Jaya','jaya@example.com',65000,3,1,CURRENT_DATE - 20),
  (12,'Jaya K','jaya@example.com',60000,3,11,CURRENT_DATE - 5);

CREATE TABLE customers (id INT PRIMARY KEY, name TEXT, city TEXT, signup_date DATE);
CREATE TABLE products (id INT PRIMARY KEY, name TEXT, category TEXT, price INT);
CREATE TABLE orders (id INT PRIMARY KEY, customer_id INT, order_date DATE, status TEXT);
CREATE TABLE order_items (order_id INT, product_id INT, qty INT, unit_price INT);
CREATE TABLE logins (user_id INT, login_date DATE);
INSERT INTO customers VALUES (1,'Meera','Hyderabad','2025-01-05'),(2,'Ravi','Pune','2025-01-20'),(3,'Sara','Hyderabad','2025-02-11'),
  (4,'Tarun','Delhi','2025-02-25'),(5,'Uma',NULL,'2025-03-02'),(6,'Vik','Pune','2025-04-15');
INSERT INTO products VALUES (1,'Laptop','Electronics',60000),(2,'Mouse','Electronics',800),(3,'Desk','Furniture',9000),
  (4,'Chair','Furniture',5000),(5,'Notebook','Stationery',100),(6,'Monitor','Electronics',12000),(7,'Lamp','Furniture',1500);
INSERT INTO orders VALUES (1,1,'2025-01-10','delivered'),(2,2,'2025-01-25','delivered'),(3,1,'2025-02-05','delivered'),
  (4,3,'2025-02-14','cancelled'),(5,2,'2025-03-03','delivered'),(6,1,'2025-03-18','delivered'),(7,4,'2025-03-20','returned'),
  (8,3,'2025-04-02','delivered'),(9,5,'2025-04-22','delivered'),(10,1,'2025-05-09','delivered'),(11,2,'2025-05-09','cancelled'),(12,3,'2025-06-01','delivered');
INSERT INTO order_items VALUES (1,1,1,58000),(1,2,2,800),(2,3,1,9000),(2,4,2,5000),(3,6,1,12000),(4,1,1,60000),
  (5,2,1,750),(5,5,10,100),(6,4,1,4800),(7,6,2,11500),(8,3,1,8500),(8,2,1,800),(9,5,20,90),(10,1,1,61000),(10,6,1,12000),(11,4,1,5000),(12,6,1,12000),(12,2,3,700);
INSERT INTO logins VALUES (1,'2025-06-01'),(1,'2025-06-02'),(1,'2025-06-03'),(1,'2025-06-05'),(2,'2025-06-01'),(2,'2025-06-03'),
  (2,'2025-06-04'),(3,'2025-06-02'),(3,'2025-06-03'),(3,'2025-06-04'),(3,'2025-06-05'),(4,'2025-06-05'),(1,'2025-06-05');
