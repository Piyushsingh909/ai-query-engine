-- init.sql

-- Drop tables if they exist to start clean
DROP TABLE IF EXISTS employees;
DROP TABLE IF EXISTS departments;

-- Create departments table
CREATE TABLE departments (
    dept_id SERIAL PRIMARY KEY,
    dept_name VARCHAR(255) NOT NULL,
    manager_id INT
);

-- Create employees table
CREATE TABLE employees (
    emp_id SERIAL PRIMARY KEY,
    full_name VARCHAR(255) NOT NULL,
    dept_id INT,
    position VARCHAR(255),
    annual_salary NUMERIC(10, 2),
    join_date DATE,
    office_location VARCHAR(255),
    FOREIGN KEY (dept_id) REFERENCES departments(dept_id)
);

-- Insert sample data for departments
INSERT INTO departments (dept_id, dept_name, manager_id) VALUES
(1, 'Engineering', 1),
(2, 'Human Resources', 4),
(3, 'Sales', 6),
(4, 'Marketing', 10),
(5, 'Finance', 13);

-- Insert sample data for employees
INSERT INTO employees (full_name, dept_id, position, annual_salary, join_date, office_location) VALUES
('Alice Johnson', 1, 'Senior Software Engineer', 120000.00, '2022-01-15', 'New York'),
('Bob Williams', 1, 'DevOps Engineer', 110000.00, '2022-03-20', 'Remote'),
('Charlie Brown', 1, 'Python Developer', 95000.00, '2023-05-10', 'New York'),
('Diana Miller', 2, 'HR Manager', 85000.00, '2021-11-01', 'Chicago'),
('Eve Davis', 2, 'Recruiter', 65000.00, '2023-02-01', 'Chicago'),
('Frank White', 3, 'Sales Director', 150000.00, '2020-08-15', 'New York'),
('Grace Green', 3, 'Account Executive', 75000.00, '2022-09-01', 'Remote'),
('Henry Black', 1, 'Frontend Developer', 90000.00, '2023-08-22', 'San Francisco'),
('Ivy Hall', 3, 'Sales Associate', 60000.00, '2023-01-30', 'San Francisco'),
('Jack King', 4, 'Marketing Director', 140000.00, '2021-06-10', 'New York'),
('Karen Wright', 4, 'Content Strategist', 70000.00, '2022-10-05', 'Remote'),
('Leo Turner', 4, 'SEO Specialist', 68000.00, '2023-03-12', 'Chicago'),
('Mia Scott', 5, 'Finance Manager', 130000.00, '2020-02-20', 'New York'),
('Noah Adams', 5, 'Financial Analyst', 80000.00, '2022-07-18', 'New York');