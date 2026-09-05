import google.generativeai as genai
import os
from typing import Optional, List, Dict, Any
import sqlite3
import json


class SQLGenerator:
    def __init__(self, api_key: str, db_path: str = "database.db"):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-1.5-flash')
        self.db_path = db_path
        self.schema_cache = None
    
    def get_database_schema(self) -> str:
        """Get the database schema as a string for context."""
        if self.schema_cache:
            return self.schema_cache
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get all tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        schema_parts = []
        for table in tables:
            table_name = table[0]
            cursor.execute(f"PRAGMA table_info({table_name});")
            columns = cursor.fetchall()
            
            col_info = []
            for col in columns:
                col_info.append(f"  {col[1]} {col[2]}")
            
            schema_parts.append(f"TABLE {table_name}:\n" + "\n".join(col_info))
            
            # Get sample data
            cursor.execute(f"SELECT * FROM {table_name} LIMIT 3;")
            samples = cursor.fetchall()
            if samples:
                schema_parts.append(f"Sample data: {samples}")
        
        conn.close()
        self.schema_cache = "\n\n".join(schema_parts)
        return self.schema_cache
    
    def generate_sql(self, user_question: str, document_context: str = "") -> Dict[str, Any]:
        """Generate SQL query from natural language question."""
        schema = self.get_database_schema()
        
        doc_section = f"\nUPLOADED DOCUMENT CONTEXT:\n{document_context}\n" if document_context and document_context != "No documents uploaded." else ""
        
        prompt = f"""You are an expert SQL generator. Convert the user's natural language question into a valid SQLite query.

DATABASE SCHEMA:
{schema}
{doc_section}

USER QUESTION: {user_question}

RULES:
1. Return ONLY the SQL query, no explanations
2. Use only tables and columns defined in the schema
3. Use proper SQLite syntax
4. If the question cannot be answered with the available schema, return "ERROR: Cannot answer with current schema"
5. For aggregation questions, use appropriate GROUP BY
6. Handle NULL values appropriately
7. Use LIMIT when appropriate for large result sets
8. Use the document context to understand business terms, filters, or additional context for the query

SQL QUERY:"""

        try:
            response = self.model.generate_content(prompt)
            sql_query = response.text.strip()
            
            # Clean up the response (remove markdown code blocks if present)
            if sql_query.startswith("```sql"):
                sql_query = sql_query[6:]
            if sql_query.startswith("```"):
                sql_query = sql_query[3:]
            if sql_query.endswith("```"):
                sql_query = sql_query[:-3]
            
            sql_query = sql_query.strip()
            
            return {
                "success": True,
                "sql": sql_query,
                "error": None
            }
        except Exception as e:
            return {
                "success": False,
                "sql": "",
                "error": f"Error generating SQL: {str(e)}"
            }
    
    def execute_query(self, sql: str) -> Dict[str, Any]:
        """Execute SQL query and return results."""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(sql)
            
            if sql.strip().upper().startswith("SELECT"):
                rows = cursor.fetchall()
                columns = [description[0] for description in cursor.description]
                data = [dict(row) for row in rows]
                conn.close()
                return {
                    "success": True,
                    "data": data,
                    "columns": columns,
                    "row_count": len(data),
                    "error": None
                }
            else:
                conn.commit()
                affected = cursor.rowcount
                conn.close()
                return {
                    "success": True,
                    "data": [],
                    "columns": [],
                    "row_count": affected,
                    "error": None,
                    "message": f"Query executed successfully. {affected} rows affected."
                }
        except Exception as e:
            return {
                "success": False,
                "data": [],
                "columns": [],
                "row_count": 0,
                "error": f"Error executing query: {str(e)}"
            }
    
    def answer_question(self, user_question: str, document_context: str = "") -> Dict[str, Any]:
        """Complete flow: generate SQL, execute, and return natural language answer."""
        # Generate SQL
        sql_result = self.generate_sql(user_question, document_context)
        if not sql_result["success"]:
            return sql_result
        
        sql = sql_result["sql"]
        
        # Execute SQL
        exec_result = self.execute_query(sql)
        if not exec_result["success"]:
            return {
                "success": False,
                "sql": sql,
                "data": [],
                "answer": "",
                "error": exec_result["error"]
            }
        
        # Generate natural language answer
        answer = self.generate_answer(user_question, sql, exec_result["data"], document_context)
        
        return {
            "success": True,
            "sql": sql,
            "data": exec_result["data"],
            "columns": exec_result["columns"],
            "row_count": exec_result["row_count"],
            "answer": answer,
            "error": None
        }
    
    def generate_answer(self, question: str, sql: str, data: List[Dict], document_context: str = "") -> str:
        """Generate natural language answer from query results."""
        if not data:
            return "No results found for your query."
        
        doc_section = f"\nDOCUMENT CONTEXT:\n{document_context}\n" if document_context and document_context != "No documents uploaded." else ""
        
        prompt = f"""You are a helpful data analyst. Given the user's question, the SQL query executed, the results, and any document context, provide a clear, concise natural language answer.

USER QUESTION: {question}
SQL QUERY: {sql}
QUERY RESULTS: {json.dumps(data, default=str)}
{doc_section}

Provide a direct answer to the user's question based on the data. Be conversational but accurate. If there are many rows, summarize key insights. Use the document context to enrich your answer with relevant background information."""

        try:
            response = self.model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            # Fallback to simple summary
            if len(data) == 1:
                row = data[0]
                return f"Found 1 result: {', '.join(f'{k}: {v}' for k, v in row.items())}"
            else:
                return f"Found {len(data)} results. First few: {data[:3]}"
    
    def suggest_queries(self, document_context: str = "") -> List[str]:
        """Suggest example queries based on schema and documents."""
        schema = self.get_database_schema()
        
        prompt = f"""Based on the database schema and any uploaded documents, suggest 5-7 useful example questions users might ask.

DATABASE SCHEMA:
{schema}

{document_context}

Return as a JSON array of strings, each being a natural language question. Focus on practical, analytical questions."""

        try:
            response = self.model.generate_content(prompt)
            text = response.text.strip()
            if text.startswith("```json"):
                text = text[7:]
            if text.startswith("```"):
                text = text[3:]
            if text.endswith("```"):
                text = text[:-3]
            return json.loads(text.strip())
        except Exception as e:
            # Fallback suggestions
            return [
                "Show all records in the database",
                "Count the number of records in each table",
                "Find the average age of students",
                "List students in class A",
                "Show students older than 20"
            ]


def create_sql_generator(api_key: str, db_path: str = "database.db") -> SQLGenerator:
    """Factory function to create SQLGenerator instance."""
    return SQLGenerator(api_key, db_path)