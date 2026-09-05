import sqlite3


# connect sqlite database
connection = sqlite3.connect('database.db')

# create a cursor object
cursor = connection.cursor()

# create a table
table_info = """
CREATE TABLE STUDENT (
    NAME VARCHAR(20),
    AGE INT,
    ADDRESS VARCHAR(50),
    CLASS VARCHAR(10)
);
"""

cursor.execute(table_info)


#insert some records 
cursor.execute("INSERT INTO STUDENT (NAME, AGE, ADDRESS, CLASS) VALUES ('John Doe', 20, '123 Main St', 'A')")
cursor.execute("INSERT INTO STUDENT (NAME, AGE, ADDRESS, CLASS) VALUES ('Jane Smith', 22, '456 Elm St', 'B')")          
cursor.execute("INSERT INTO STUDENT (NAME, AGE, ADDRESS, CLASS) VALUES ('Alice Johnson', 19, '789 Oak St', 'A')")   
cursor.execute("INSERT INTO STUDENT (NAME, AGE, ADDRESS, CLASS) VALUES ('Bob Brown', 21, '321 Pine St', 'C')")


#DISPLAY ALL RECORDS
print("All records in the STUDENT table:")
cursor.execute("SELECT * FROM STUDENT")
records = cursor.fetchall()
for record in records:
    print(record)

## close the cursor and connection
connection.commit()
connection.close()    