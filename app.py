import streamlit as st
import os
from dotenv import load_dotenv
import pandas as pd

from document_processor import process_uploaded_file, get_document_summary
from sql_generator import create_sql_generator

# Load environment variables
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="Text-to-SQL Assistant",
    page_icon="🗄️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1f2937;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.1rem;
        color: #6b7280;
        margin-bottom: 2rem;
    }
    .stAlert > div {
        padding: 1rem;
        border-radius: 0.5rem;
    }
    .sql-block {
        background-color: #1e1e1e;
        color: #d4d4d4;
        padding: 1rem;
        border-radius: 0.5rem;
        font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
        font-size: 0.9rem;
        overflow-x: auto;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1rem;
        border-radius: 0.5rem;
        color: white;
        text-align: center;
    }
    .document-card {
        border: 1px solid #e5e7eb;
        border-radius: 0.5rem;
        padding: 1rem;
        margin-bottom: 0.5rem;
        background: #fafafa;
    }
    .success-badge {
        background: #dcfce7;
        color: #166534;
        padding: 0.25rem 0.75rem;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .error-badge {
        background: #fee2e2;
        color: #991b1b;
        padding: 0.25rem 0.75rem;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """Initialize session state variables."""
    if "documents" not in st.session_state:
        st.session_state.documents = []
    if "sql_generator" not in st.session_state:
        st.session_state.sql_generator = None
    if "query_history" not in st.session_state:
        st.session_state.query_history = []
    if "api_key_set" not in st.session_state:
        st.session_state.api_key_set = False
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []


def get_api_key():
    """Get API key from environment or session state."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key and "gemini_api_key" in st.session_state:
        api_key = st.session_state.gemini_api_key
    return api_key


def initialize_generator():
    """Initialize the SQL generator with API key."""
    api_key = get_api_key()
    if api_key and not st.session_state.sql_generator:
        try:
            st.session_state.sql_generator = create_sql_generator(api_key)
            st.session_state.api_key_set = True
        except Exception as e:
            st.error(f"Failed to initialize SQL generator: {e}")
            st.session_state.api_key_set = False


def render_sidebar():
    """Render the sidebar with configuration and document upload."""
    with st.sidebar:
        st.markdown("### ⚙️ Configuration")
        
        # API Key input
        api_key = get_api_key()
        if not api_key:
            st.warning("⚠️ No API key found")
            input_key = st.text_input(
                "Gemini API Key",
                type="password",
                placeholder="Enter your Google AI Studio API key",
                help="Get your API key from https://aistudio.google.com/apikey"
            )
            if input_key:
                st.session_state.gemini_api_key = input_key
                st.rerun()
        else:
            st.success("✅ API Key configured")
            if st.button("🔄 Reinitialize Generator"):
                st.session_state.sql_generator = None
                st.session_state.api_key_set = False
                initialize_generator()
                st.rerun()
        
        st.divider()
        
        # Document Upload Section
        st.markdown("### 📄 Document Upload")
        st.caption("Upload PDF or TXT files to provide context for queries")
        
        uploaded_files = st.file_uploader(
            "Choose files",
            type=["pdf", "txt"],
            accept_multiple_files=True,
            label_visibility="collapsed"
        )
        
        if uploaded_files:
            for uploaded_file in uploaded_files:
                # Check if already processed
                if not any(doc["file_name"] == uploaded_file.name for doc in st.session_state.documents):
                    with st.spinner(f"Processing {uploaded_file.name}..."):
                        result = process_uploaded_file(uploaded_file)
                        st.session_state.documents.append(result)
                    if result["success"]:
                        st.success(f"✅ {uploaded_file.name} processed")
                    else:
                        st.error(f"❌ {uploaded_file.name}: {result['error']}")
        
        # Display uploaded documents
        if st.session_state.documents:
            st.divider()
            st.markdown("### 📚 Uploaded Documents")
            for i, doc in enumerate(st.session_state.documents):
                with st.container():
                    col1, col2 = st.columns([4, 1])
                    with col1:
                        st.markdown(f"**{doc['file_name']}**")
                        st.caption(f"{doc['file_type']} • {doc['file_size']} bytes")
                    with col2:
                        if doc["success"]:
                            st.markdown('<span class="success-badge">Ready</span>', unsafe_allow_html=True)
                        else:
                            st.markdown(f'<span class="error-badge">Error</span>', unsafe_allow_html=True)
                    
                    if doc["success"]:
                        with st.expander("Preview"):
                            st.text(doc["content"][:1000] + ("..." if len(doc["content"]) > 1000 else ""))
                    
                    if st.button("🗑️", key=f"del_{i}", help="Remove document"):
                        st.session_state.documents.pop(i)
                        st.rerun()
        
        st.divider()
        
        # Database Info
        st.markdown("### 🗄️ Database")
        if st.session_state.sql_generator:
            schema = st.session_state.sql_generator.get_database_schema()
            with st.expander("View Schema"):
                st.code(schema, language="sql")
        
        # Query History
        if st.session_state.query_history:
            st.divider()
            st.markdown("### 🕐 Query History")
            for i, hist in enumerate(reversed(st.session_state.query_history[-5:])):
                with st.expander(f"Q: {hist['question'][:50]}..."):
                    st.code(hist['sql'], language="sql")
                    st.caption(f"Rows: {hist['row_count']} • {hist['timestamp']}")


def render_main_content():
    """Render the main content area."""
    st.markdown('<h1 class="main-header">🗄️ Text-to-SQL Assistant</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Convert natural language to SQL queries, execute them, and get intelligent answers</p>', unsafe_allow_html=True)
    
    # Initialize generator
    initialize_generator()
    
    if not st.session_state.api_key_set:
        st.info("👈 Please configure your Gemini API key in the sidebar to get started")
        st.markdown("""
        ### Getting Started
        1. **Get an API Key**: Visit [Google AI Studio](https://aistudio.google.com/apikey) to create your free API key
        2. **Enter the Key**: Paste it in the sidebar configuration panel
        3. **Upload Documents** (optional): Add PDF or TXT files for additional context
        4. **Ask Questions**: Type your questions in natural language below
        
        ### Features
        - 🤖 **Natural Language to SQL**: Ask questions in plain English
        - 📄 **Document Context**: Upload documents to enhance query understanding
        - ⚡ **Instant Execution**: Bounded read-only queries run on your SQLite database
        - 💬 **Smart Answers**: Get natural language explanations of results
        - 📊 **Data Visualization**: View results as tables with export options
        - 🕐 **Query History**: Track and reuse previous queries
        """)
        return
    
    # Initialize use_docs
    use_docs = False
    
    # Document context indicator
    if st.session_state.documents:
        doc_count = sum(1 for d in st.session_state.documents if d["success"])
        if doc_count > 0:
            st.info(f"📄 **{doc_count} document(s) loaded** - Enable document context to include this text in Gemini requests")
    
    # Document context summary (will be updated after checkbox)
    doc_context = get_document_summary(st.session_state.documents) if st.session_state.documents else "No documents uploaded."
    
    st.caption("SQL generation sends your question and database column metadata to Gemini. "
               "Document text and result rows are shared only when enabled below.")

    # Query Input
    st.markdown("### 💬 Ask Your Question")
    
    # Use session state for question input to handle suggestion clicks
    default_question = st.session_state.get("current_question", "")
    question = st.text_area(
        "Enter your question in natural language:",
        value=default_question,
        placeholder="e.g., Show me all students in class A who are older than 20",
        height=100,
        key="question_input"
    )
    
    # Clear the suggestion after use
    if "current_question" in st.session_state:
        del st.session_state.current_question
    
    col1, col2, col3 = st.columns([1, 1, 4])
    with col1:
        generate_btn = st.button("🔍 Generate SQL", type="primary", use_container_width=True)
    with col2:
        execute_btn = st.button("▶️ Generate & Execute", type="secondary", use_container_width=True)
    with col3:
        if st.session_state.documents:
            use_docs = st.checkbox("📄 Use document context", value=False, help="Sends extracted uploaded-document text to Gemini")
        else:
            use_docs = False
    
    allow_result_sharing = st.checkbox("Allow Gemini to summarize returned rows", value=False,
        help="Sends the returned database rows, SQL and question to Gemini. Leave off for a local summary.")

    # Update doc_context based on checkbox
    doc_context = get_document_summary(st.session_state.documents) if (st.session_state.documents and use_docs) else "No documents uploaded."
    
    # Process query
    if (generate_btn or execute_btn) and question.strip():
        with st.spinner("Generating SQL query..."):
            result = st.session_state.sql_generator.generate_sql(question, doc_context)
        
        if result["success"]:
            st.session_state.last_sql = result["sql"]
            st.session_state.last_question = question
            
            # Show generated SQL
            st.markdown("### 📝 Generated SQL")
            st.code(result["sql"], language="sql")
            
            if execute_btn:
                with st.spinner("Executing query..."):
                    exec_result = st.session_state.sql_generator.execute_query(result["sql"])
                
                if exec_result["success"]:
                    # Store in history
                    from datetime import datetime
                    st.session_state.query_history.append({
                        "question": question,
                        "sql": result["sql"],
                        "row_count": exec_result["row_count"],
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    })
                    
                    # Generate answer
                    with st.spinner("Generating answer..."):
                        answer = st.session_state.sql_generator.generate_answer(
                            question, result["sql"], exec_result["data"], doc_context,
                            allow_result_sharing=allow_result_sharing
                        )
                    
                    # Display results
                    render_results(exec_result, answer)
                    
                    # Add to chat history
                    st.session_state.chat_history.append({
                        "question": question,
                        "sql": result["sql"],
                        "answer": answer,
                        "data": exec_result["data"],
                        "columns": exec_result["columns"],
                        "row_count": exec_result["row_count"],
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    })
                else:
                    st.error(f"❌ Execution Error: {exec_result['error']}")
        else:
            st.error(f"❌ Generation Error: {result['error']}")
    
    # Show last generated SQL if available (for re-execution)
    elif "last_sql" in st.session_state and st.session_state.last_sql:
        st.markdown("### 📝 Last Generated SQL")
        st.code(st.session_state.last_sql, language="sql")
        
        if st.button("▶️ Execute Last Query"):
            with st.spinner("Executing query..."):
                exec_result = st.session_state.sql_generator.execute_query(st.session_state.last_sql)
            
            if exec_result["success"]:
                answer = st.session_state.sql_generator.generate_answer(
                    st.session_state.last_question, st.session_state.last_sql,
                    exec_result["data"], doc_context, allow_result_sharing=allow_result_sharing
                )
                render_results(exec_result, answer)
                
                # Add to chat history
                from datetime import datetime
                st.session_state.chat_history.append({
                    "question": st.session_state.last_question,
                    "sql": st.session_state.last_sql,
                    "answer": answer,
                    "data": exec_result["data"],
                    "columns": exec_result["columns"],
                    "row_count": exec_result["row_count"],
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                })
            else:
                st.error(f"❌ Execution Error: {exec_result['error']}")

    # Render chat history at the bottom
    render_chat_history()


def render_results(exec_result: dict, answer: str):
    """Render query execution results."""
    st.markdown("### 📊 Results")
    
    # Answer
    if answer:
        st.markdown("#### 💡 Answer")
        st.info(answer)
    
    # Metrics
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Rows Returned", exec_result["row_count"])
    with col2:
        st.metric("Columns", len(exec_result["columns"]))
    with col3:
        st.metric("Status", "✅ Success")
    
    # Data table
    if exec_result["data"]:
        st.markdown("#### 📋 Data Table")
        df = pd.DataFrame(exec_result["data"])
        st.dataframe(df, use_container_width=True, hide_index=True)
        
        # Download button
        csv = df.to_csv(index=False)
        st.download_button(
            label="📥 Download as CSV",
            data=csv,
            file_name="query_results.csv",
            mime="text/csv"
        )
    else:
        st.info("No data returned")


def render_chat_history():
    """Render chat history in a conversational format."""
    if not st.session_state.chat_history:
        return
    
    st.divider()
    st.markdown("### 💬 Chat History")
    
    for i, chat in enumerate(reversed(st.session_state.chat_history)):
        with st.expander(f"💬 {chat['question'][:60]}...", expanded=(i == 0)):
            st.markdown(f"**Question:** {chat['question']}")
            st.markdown(f"**SQL:**")
            st.code(chat['sql'], language="sql")
            if chat['answer']:
                st.markdown(f"**Answer:** {chat['answer']}")
            if chat['data']:
                st.markdown(f"**Results:** {chat['row_count']} rows")
                df = pd.DataFrame(chat['data'])
                st.dataframe(df, use_container_width=True, hide_index=True)
            st.caption(f"⏰ {chat['timestamp']}")


def main():
    init_session_state()
    render_sidebar()
    render_main_content()


if __name__ == "__main__":
    main()