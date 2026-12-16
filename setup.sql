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
