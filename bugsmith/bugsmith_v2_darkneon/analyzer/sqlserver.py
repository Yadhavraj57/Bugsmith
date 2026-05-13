import pyodbc
server = 'VishnusharanCS\\MSSQLSERVER2022'
database = 'AdventureWorks2022'
username = 'VishnuUser'
password = 'StrongPassword@123'

connection_string = (
    "DRIVER={ODBC Driver 18 for SQL Server};"
    f"SERVER={server};"
    f"DATABASE={database};"
    f"UID={username};"
    f"PWD={password};"
    "TrustServerCertificate=yes;"
)

try:
    conn = pyodbc.connect(connection_string)
    print("✅ Connected successfully!")

    cursor = conn.cursor()
    zipcode = input("Enter a Zip Code: ")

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

    if result:
        print(f"People living in ZIP code {zipcode}: {result[0]}")
    else:
        print("No data found for that ZIP code.")

except Exception as e:
    print("❌ Error:", e)

finally:
    if 'conn' in locals():
        conn.close()
        print("🔒 Connection closed.")
