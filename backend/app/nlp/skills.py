"""Custom technical dictionaries (generic NER does not know most of these)."""
SKILLS = {  # canonical: (category, [aliases])
 "Python": ("languages", ["python3"]), "Java": ("languages", []), "C++": ("languages", ["cpp"]), "C#": ("languages", ["csharp"]),
 "JavaScript": ("languages", ["js", "javascript es6", "es6"]), "TypeScript": ("languages", ["ts"]), "Go": ("languages", ["golang"]),
 "Rust": ("languages", []), "Kotlin": ("languages", []), "Swift": ("languages", []), "PHP": ("languages", []), "Ruby": ("languages", []),
 "SQL": ("languages", ["pl/sql", "t-sql"]), "HTML": ("languages", ["html5"]), "CSS": ("languages", ["css3"]), "Bash": ("languages", ["shell scripting"]),
 "Dart": ("languages", []), "MATLAB": ("languages", []),
 "React": ("frameworks", ["reactjs", "react.js", "react js"]), "Angular": ("frameworks", ["angularjs"]), "Vue.js": ("frameworks", ["vue", "vuejs"]),
 "Next.js": ("frameworks", ["nextjs"]), "Node.js": ("frameworks", ["nodejs", "node js", "node"]), "Express.js": ("frameworks", ["express", "expressjs", "express js"]),
 "Django": ("frameworks", []), "Flask": ("frameworks", []), "FastAPI": ("frameworks", []), "Spring Boot": ("frameworks", ["springboot"]), "Spring": ("frameworks", []),
 "Bootstrap": ("frameworks", []), "Tailwind CSS": ("frameworks", ["tailwind", "tailwindcss"]), "jQuery": ("frameworks", []), "Redux": ("frameworks", []),
 "React Native": ("frameworks", []), "Flutter": ("frameworks", []), "TensorFlow": ("frameworks", []), "PyTorch": ("frameworks", []),
 "Scikit-learn": ("frameworks", ["sklearn", "scikit learn"]), "Pandas": ("frameworks", []), "NumPy": ("frameworks", []), "OpenCV": ("frameworks", []),
 "spaCy": ("frameworks", []), "NLTK": ("frameworks", []), "Mongoose": ("frameworks", []), "Socket.IO": ("frameworks", ["socket.io", "socketio"]),
 "Streamlit": ("frameworks", []), "Material UI": ("frameworks", ["mui"]), "Vite": ("frameworks", []),
 "MongoDB": ("databases", ["mongo", "mongo db"]), "MySQL": ("databases", []), "PostgreSQL": ("databases", ["postgres"]), "SQLite": ("databases", []),
 "Oracle": ("databases", []), "Redis": ("databases", []), "Firebase": ("databases", []), "Firestore": ("databases", []), "DynamoDB": ("databases", []),
 "SQL Server": ("databases", ["mssql"]), "Cassandra": ("databases", []),
 "Git": ("tools", []), "GitHub": ("tools", []), "Docker": ("tools", []), "Kubernetes": ("tools", ["k8s"]), "AWS": ("tools", ["amazon web services"]),
 "Azure": ("tools", []), "GCP": ("tools", ["google cloud"]), "Linux": ("tools", []), "Postman": ("tools", []), "VS Code": ("tools", ["vscode"]),
 "Jenkins": ("tools", []), "CI/CD": ("tools", ["ci cd"]), "Figma": ("tools", []), "Vercel": ("tools", []), "Render": ("tools", []), "Heroku": ("tools", []),
 "Netlify": ("tools", []), "Jira": ("tools", []), "Nginx": ("tools", []), "Webpack": ("tools", []), "npm": ("tools", []), "Canva": ("tools", []),
 "AWS Lambda": ("tools", []), "Amazon S3": ("tools", ["s3"]), "EC2": ("tools", []),
 "REST API": ("concepts", ["rest apis", "restful api", "restful apis", "rest api", "restful"]), "GraphQL": ("concepts", []), "JWT": ("concepts", ["json web token"]),
 "OOP": ("concepts", ["oops", "object oriented programming", "object-oriented programming"]), "Data Structures": ("concepts", ["dsa", "data structures and algorithms"]),
 "Algorithms": ("concepts", []), "DBMS": ("concepts", ["database management system"]), "Operating Systems": ("concepts", ["operating system", "os concepts"]),
 "Computer Networks": ("concepts", ["computer networking", "networking"]), "Machine Learning": ("concepts", ["ml"]), "NLP": ("concepts", ["natural language processing"]),
 "Deep Learning": ("concepts", []), "Agile": ("concepts", ["scrum"]), "Microservices": ("concepts", []), "OAuth": ("concepts", []), "WebSockets": ("concepts", ["websocket"]),
 "Responsive Design": ("concepts", ["responsive web design"]), "Cloud Computing": ("concepts", []), "Serverless": ("concepts", []), "Unit Testing": ("concepts", ["jest", "pytest"]),
}
STRICT_SINGLE = {"C": "languages", "R": "languages"}   # only accepted inside a skills section

SKILL_TO_TOPIC = {
 "Python": "Python", "Java": "Java", "C++": "C++", "C": "C++", "JavaScript": "JavaScript", "TypeScript": "JavaScript", "React": "React", "Next.js": "React",
 "Redux": "React", "React Native": "React", "Node.js": "Node.js", "Express.js": "Express.js", "MongoDB": "MongoDB", "Mongoose": "MongoDB",
 "SQL": "SQL", "MySQL": "SQL", "PostgreSQL": "SQL", "SQLite": "SQL", "Oracle": "SQL", "SQL Server": "SQL", "DBMS": "DBMS",
 "REST API": "REST APIs", "HTML": "HTML/CSS", "CSS": "HTML/CSS", "Bootstrap": "HTML/CSS", "Tailwind CSS": "HTML/CSS", "OOP": "OOP",
 "Data Structures": "Data Structures and Algorithms", "Algorithms": "Data Structures and Algorithms", "Operating Systems": "Operating Systems", "Computer Networks": "Computer Networks",
}
RELATED_TOPICS = {
 "React": ["JavaScript", "HTML/CSS", "Node.js"], "JavaScript": ["React", "Node.js", "HTML/CSS"], "Node.js": ["Express.js", "JavaScript", "REST APIs", "MongoDB"],
 "Express.js": ["Node.js", "REST APIs", "MongoDB"], "MongoDB": ["Node.js", "Express.js", "DBMS", "SQL"], "REST APIs": ["Express.js", "Node.js", "Computer Networks"],
 "SQL": ["DBMS"], "DBMS": ["SQL", "MongoDB"], "Java": ["OOP", "Data Structures and Algorithms"], "C++": ["OOP", "Data Structures and Algorithms"],
 "Python": ["OOP", "Data Structures and Algorithms"], "OOP": ["Java", "C++", "Python"], "Operating Systems": ["Computer Networks"], "Computer Networks": ["Operating Systems", "REST APIs"],
 "HTML/CSS": ["JavaScript", "React"], "Data Structures and Algorithms": ["Java", "Python", "C++"],
}
FOCUS_TERMS = ["frontend", "front end", "backend", "back end", "full stack", "dashboard", "ui", "user interface", "api", "apis", "database", "authentication", "testing",
               "deployment", "reusable components", "components", "login", "payments", "reports", "analytics", "chatbot", "model", "website", "web application",
               "mobile app", "integration", "automation", "data pipeline", "backend services", "forms", "charts"]
