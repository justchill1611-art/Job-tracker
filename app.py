from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3
from groq import Groq
from dotenv import load_dotenv
import os

load_dotenv()
app = Flask(__name__)
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def init_db():
    conn = sqlite3.connect('jobs.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS jobs
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  company TEXT NOT NULL,
                  role TEXT NOT NULL,
                  date TEXT,
                  status TEXT DEFAULT 'Applied',
                  notes TEXT)''')
    conn.commit()
    conn.close()

def get_jobs():
    conn = sqlite3.connect('jobs.db')
    c = conn.cursor()
    c.execute('SELECT * FROM jobs')
    jobs = c.fetchall()
    conn.close()
    return jobs

@app.route('/')
def index():
    jobs = get_jobs()
    total = len(jobs)
    applied = len([j for j in jobs if j[4] == 'Applied'])
    interview = len([j for j in jobs if j[4] == 'Interview'])
    offer = len([j for j in jobs if j[4] == 'Offer'])
    rejected = len([j for j in jobs if j[4] == 'Rejected'])
    return render_template('index.html', jobs=jobs, total=total,
                           applied=applied, interview=interview,
                           offer=offer, rejected=rejected)

@app.route('/add', methods=['POST'])
def add_job():
    company = request.form['company']
    role = request.form['role']
    date = request.form['date']
    status = request.form['status']
    notes = request.form['notes']
    conn = sqlite3.connect('jobs.db')
    c = conn.cursor()
    c.execute('INSERT INTO jobs (company, role, date, status, notes) VALUES (?, ?, ?, ?, ?)',
              (company, role, date, status, notes))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/delete/<int:id>')
def delete_job(id):
    conn = sqlite3.connect('jobs.db')
    c = conn.cursor()
    c.execute('DELETE FROM jobs WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/update_status/<int:id>', methods=['POST'])
def update_status(id):
    status = request.form['status']
    conn = sqlite3.connect('jobs.db')
    c = conn.cursor()
    c.execute('UPDATE jobs SET status = ? WHERE id = ?', (status, id))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/ask-ai', methods=['POST'])
def ask_ai():
    data = request.get_json()
    question = data['question']
    jobs = get_jobs()
    jobs_text = "\n".join([f"Company: {j[1]}, Role: {j[2]}, Date: {j[3]}, Status: {j[4]}, Notes: {j[5]}" for j in jobs])

    prompt = f"""You are a helpful job search assistant.
Here are the job applications:
{jobs_text}

User question: {question}
Give helpful, encouraging and concise advice."""

    chat = client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model="llama-3.1-8b-instant",
    )
    answer = chat.choices[0].message.content
    return jsonify({"answer": answer})

if __name__ == '__main__':
    init_db()
    app.run(debug=True)