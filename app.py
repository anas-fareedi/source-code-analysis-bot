from langchain_chroma import Chroma
from src.helper import load_embedding
from dotenv import load_dotenv
import os
from src.helper import repo_ingestion
from flask import Flask, render_template, jsonify, request
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough

app = Flask(__name__)

load_dotenv()

GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')
os.environ["GEMINI_API_KEY"] = GEMINI_API_KEY

embeddings = load_embedding()
persist_directory = "db"

vectordb = Chroma(persist_directory=persist_directory,
                  embedding_function=embeddings)

llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash-lite", temperature=0.1, max_tokens=6000)
retriever = vectordb.as_retriever(search_type="mmr", search_kwargs={"k": 8})

def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)

qa_system_prompt = """You are an expert code assistant. Use the following pieces of retrieved context 
from a code repository to answer the question. If you don't know the answer, say that you don't know. 
Provide detailed explanations with code examples when relevant.

Context:
{context}

Question: {input}"""

qa_prompt = ChatPromptTemplate.from_template(qa_system_prompt)

# Build the RAG chain using LCEL
rag_chain = (
    {"context": retriever | format_docs, "input": RunnablePassthrough()}
    | qa_prompt
    | llm
    | StrOutputParser()
)

@app.route('/', methods=["GET", "POST"])
def index():
    return render_template('index.html')


@app.route('/chatbot', methods=["GET", "POST"])
def gitRepo():

    if request.method == 'POST':
        user_input = request.form['question']
        repo_ingestion(user_input)
        os.system("python store_index.py")

    return jsonify({"response": str(user_input) })

@app.route("/get", methods=["GET", "POST"])
def chat():
    msg = request.form["msg"]
    user_input = msg
    print(user_input)

    if user_input == "clear":
        os.system("rm -rf repo")
        return "Repository cleared."

    result = rag_chain.invoke(user_input)
    print(result)
    return str(result)

if __name__ == '__main__':
    app.run(host="0.0.0.0",port=8080,debug=True)