from flask import Flask, render_template, request, redirect, session
import sqlite3, random, datetime

app = Flask(__name__)
app.secret_key = "techquiz_secure_key"

ADMIN_PASSCODE = "akash@3003"


def get_db():
    return sqlite3.connect("techquiz.db")


def init_db():
    db = get_db()
    c = db.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS teams(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        team_name TEXT UNIQUE,
        lead TEXT,
        m1 TEXT,
        m2 TEXT,
        m3 TEXT,
        score TEXT,
        time TEXT
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS questions(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        question TEXT,
        A TEXT,
        B TEXT,
        C TEXT,
        D TEXT,
        answer TEXT,
        difficulty TEXT
    )''')

    db.commit()

    if c.execute("SELECT COUNT(*) FROM questions").fetchone()[0] == 0:

        questions = [
            # EASY (5)
            ("Ohm’s Law formula?","V=IR","I=VR","R=VI","P=IR","A","Easy"),
            ("Unit of Capacitance?","Farad","Ohm","Henry","Volt","A","Easy"),
            ("AND gate output 1,1?","0","1","Depends","None","B","Easy"),
            ("Voltage unit?","Ampere","Ohm","Volt","Watt","C","Easy"),
            ("Diode characteristic?","Unidirectional","Bidirectional","AC","None","A","Easy"),

            # MEDIUM (5)
            ("RC time constant?","RC","R/C","R+C","C/R","A","Medium"),
            ("Flip flop stores?","Voltage","Current","1 bit","2 bits","C","Medium"),
            ("Full form BJT?","Binary","Bipolar Junction Transistor","Base","None","B","Medium"),
            ("Frequency formula?","1/T","T","T/1","1+T","A","Medium"),
            ("Half wave rectifier efficiency?","40%","81%","100%","20%","A","Medium"),

            # HARD (5)
            ("MOSFET controlled by?","Voltage","Current","Power","Resistance","A","Hard"),
            ("Nyquist rate?","2B","B","1/B","B/2","A","Hard"),
            ("K-map used for?","Amplify","Simplify","Filter","Convert","B","Hard"),
            ("Ideal op-amp gain?","0","1","Infinite","10","C","Hard"),
            ("Z transform used in?","Analog","Digital","Thermal","Mechanical","B","Hard"),

            # EXTREME (5)
            ("10-bit ADC resolution?","1024","1/1024","512","1/512","B","Extreme"),
            ("Shannon capacity uses?","Bandwidth & SNR","Voltage","Power","Resistance","A","Extreme"),
            ("PLL stands for?","Phase Locked Loop","Power Loop","Pulse Logic","None","A","Extreme"),
            ("CMOS inverter uses?","NMOS","PMOS","NMOS & PMOS","BJT","C","Extreme"),
            ("ARM is?","Architecture","Amplifier","Filter","Sensor","A","Extreme"),
        ]

        c.executemany("INSERT INTO questions(question,A,B,C,D,answer,difficulty) VALUES(?,?,?,?,?,?,?)", questions)
        db.commit()

    db.close()


init_db()


@app.route("/")
def welcome():
    return render_template("welcome.html")


@app.route("/role", methods=["GET","POST"])
def role():
    if request.method == "POST":
        if request.form["role"] == "admin":
            if request.form["passcode"] == ADMIN_PASSCODE:
                session["admin"] = True
                return redirect("/admin")
            else:
                return "Wrong Passcode!"
        return redirect("/register")
    return render_template("role.html")


@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        team = request.form["team"].strip()

        db = get_db()
        if db.execute("SELECT * FROM teams WHERE team_name=?", (team,)).fetchone():
            return "Team already exists!"

        db.execute("INSERT INTO teams(team_name,lead,m1,m2,m3) VALUES(?,?,?,?,?)",
                   (team,request.form["lead"],request.form["m1"],
                    request.form.get("m2"),request.form.get("m3")))
        db.commit()
        db.close()

        session["team"] = team
        session["start_time"] = datetime.datetime.now().timestamp()

        db = get_db()
        questions = db.execute("SELECT * FROM questions").fetchall()
        db.close()

        random.shuffle(questions)
        session["questions"] = questions

        return redirect("/quiz")

    return render_template("register.html")


@app.route("/quiz")
def quiz():
    if "questions" not in session:
        return redirect("/")
    return render_template("quiz.html",questions=session["questions"])


@app.route("/cheat")
def cheat():
    if "team" in session:
        db = get_db()
        db.execute("UPDATE teams SET score='Disqualified', time='--' WHERE team_name=?",
                   (session["team"],))
        db.commit()
        db.close()
    session.clear()
    return "",204


@app.route("/result", methods=["POST"])
def result():
    if "questions" not in session:
        return redirect("/")

    questions = session["questions"]
    score = 0
    review = []

    for i,q in enumerate(questions):
        selected = request.form.get(str(i))
        correct = q[6]

        if selected == correct:
            score += 1

        review.append({
            "question": q[1],
            "selected": selected,
            "correct": correct,
            "A": q[2],
            "B": q[3],
            "C": q[4],
            "D": q[5]
        })

    end_time = datetime.datetime.now().timestamp()
    time_taken = round(end_time - session["start_time"])

    db = get_db()
    db.execute("UPDATE teams SET score=?, time=? WHERE team_name=?",
               (score, time_taken, session["team"]))
    db.commit()
    db.close()

    session.clear()

    if score >= 16:
        evaluation = "Tech Master"
    elif score >= 11:
        evaluation = "Very Good"
    elif score >= 6:
        evaluation = "Good"
    else:
        evaluation = "Needs Improvement"

    return render_template("result.html",
                           score=score,
                           evaluation=evaluation,
                           review=review,
                           time_taken=time_taken)


@app.route("/leaderboard")
def leaderboard():
    db = get_db()
    teams = db.execute("""
        SELECT team_name, score, time 
        FROM teams 
        ORDER BY 
            CASE WHEN score='Disqualified' THEN -1 ELSE score END DESC,
            time ASC
    """).fetchall()
    db.close()
    return render_template("leaderboard.html", teams=teams)


@app.route("/admin")
def admin():
    if not session.get("admin"):
        return redirect("/")
    db = get_db()
    teams = db.execute("SELECT id,team_name,score,time FROM teams ORDER BY score DESC").fetchall()
    db.close()
    return render_template("admin.html",teams=teams)


@app.route("/remove/<int:id>")
def remove(id):
    if not session.get("admin"):
        return redirect("/")
    db = get_db()
    db.execute("DELETE FROM teams WHERE id=?", (id,))
    db.commit()
    db.close()
    return redirect("/admin")


import os

import os

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
