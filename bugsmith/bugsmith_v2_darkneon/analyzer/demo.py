# - Create SQL Login
 #- Grant Permissions
 #- Write Python program to connect to database and execute SQL 
# = Input - Zip Code and Output - Number of People live in that ZipCode
import pypyodbc as odbc
DRIVER_NAME = 'SQL Server'
SERVER_NAME = r'VishnusharanCS\MSSQLSERVER2022'
DATABASE_NAME = 'AdventureWorks2022'
connection_string = f"""
DRIVER={{{DRIVER_NAME}}};
SERVER={SERVER_NAME};
DATABASE={DATABASE_NAME};
Trusted_Connection=yes;
"""
conn = odbc.connect(connection_string)
print(" Connected successfully!\n")

cursor = conn.cursor()

zipcode = input("Enter a ZIP code: ").strip()

query = """
    SELECT COUNT(*) AS PeopleCount
    FROM Person.Person AS p
    INNER JOIN Person.BusinessEntityAddress AS bea
        ON p.BusinessEntityID = bea.BusinessEntityID
    INNER JOIN Person.Address AS a
        ON bea.AddressID = a.AddressID
    WHERE a.PostalCode = ?
"""
cursor.execute(query, (zipcode,))
result = cursor.fetchone()
if result and result[0] > 0:
    print(f"People living in ZIP code {zipcode}: {result[0]}")
else:
    print(f"No data found for ZIP code {zipcode}.")

conn.close()
print("\n Connection closed.")
