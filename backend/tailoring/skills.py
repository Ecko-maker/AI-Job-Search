# backend/tailoring/skills.py
# ─────────────────────────────────────────────────────────────
# Curated skill vocabulary for the tailoring checker.
# Each entry: (canonical, aliases, case_sensitive).
# case_sensitive=True for names that are also ordinary English words
# ("Excel", "Swift", "Spring") so "excel at" isn't read as a skill.
# Anything not listed is still caught if it *looks* like a technology
# (see claims._TECH_TOKEN_RES) or appears in the job description.
# ─────────────────────────────────────────────────────────────

SKILLS: list[tuple[str, tuple[str, ...], bool]] = [
    # Languages
    ("Python", ("python3",), False), ("Java", (), False), ("JavaScript", ("JS", "ECMAScript"), False),
    ("TypeScript", ("TS",), False), ("C++", ("cpp",), False), ("C#", ("csharp",), False),
    ("Golang", ("Go lang",), False), ("Rust", (), True), ("Ruby", (), False), ("PHP", (), False),
    ("Kotlin", (), False), ("Swift", (), True), ("Scala", (), False), ("R language", (), False),
    ("SQL", (), False), ("Bash", ("shell scripting",), False), ("MATLAB", (), False), ("Perl", (), False),
    ("Haskell", (), False), ("Elixir", (), False), ("Dart", (), True), ("Solidity", (), False),
    # Web / frameworks
    ("React", ("React.js", "ReactJS"), False), ("Angular", ("AngularJS",), False), ("Vue", ("Vue.js",), False),
    ("Next.js", ("NextJS",), False), ("Node.js", ("NodeJS",), False), ("Express", ("Express.js",), True),
    ("Django", (), False), ("Flask", (), True), ("FastAPI", (), False), ("Spring", ("Spring Boot",), True),
    ("Rails", ("Ruby on Rails",), True), ("Laravel", (), False), (".NET", ("dotnet", "ASP.NET"), False),
    ("GraphQL", (), False), ("REST", ("RESTful", "REST APIs", "REST API"), True), ("gRPC", (), False),
    ("HTML", ("HTML5",), False), ("CSS", ("CSS3",), False), ("Tailwind", ("TailwindCSS",), False),
    ("Redux", (), False), ("jQuery", (), False), ("Svelte", (), False),
    # Data / ML
    ("PostgreSQL", ("Postgres",), False), ("MySQL", (), False), ("MongoDB", ("Mongo",), False),
    ("Redis", (), False), ("Elasticsearch", ("Elastic",), False), ("Cassandra", (), False),
    ("DynamoDB", (), False), ("Snowflake", (), True), ("BigQuery", (), False), ("Redshift", (), False),
    ("Databricks", (), False), ("Spark", ("Apache Spark", "PySpark"), True), ("Hadoop", (), False),
    ("Kafka", ("Apache Kafka",), False), ("Airflow", ("Apache Airflow",), False), ("dbt", (), True),
    ("Pandas", (), False), ("NumPy", (), False), ("scikit-learn", ("sklearn",), False),
    ("TensorFlow", (), False), ("PyTorch", (), False), ("Keras", (), False), ("XGBoost", (), False),
    ("Machine Learning", ("ML",), False), ("Deep Learning", (), False), ("NLP", ("natural language processing",), False),
    ("Computer Vision", (), False), ("LLM", ("LLMs", "large language models"), False), ("MLOps", (), False),
    ("Tableau", (), False), ("Power BI", ("PowerBI",), False), ("Looker", (), True), ("Excel", (), True),
    ("ETL", (), False), ("Data Visualization", (), False), ("Statistics", (), False), ("A/B Testing", ("AB testing",), False),
    # Cloud / infra
    ("AWS", ("Amazon Web Services",), False), ("GCP", ("Google Cloud", "Google Cloud Platform"), False),
    ("Azure", ("Microsoft Azure",), False), ("Docker", (), False), ("Kubernetes", ("k8s",), False),
    ("Terraform", (), False), ("Ansible", (), False), ("Helm", (), True), ("Jenkins", (), False),
    ("GitHub Actions", (), False), ("GitLab CI", (), False), ("CI/CD", ("CICD", "continuous integration"), False),
    ("Linux", (), False), ("Nginx", (), False), ("Serverless", (), True), ("Lambda", ("AWS Lambda",), True),
    ("EC2", (), False), ("S3", (), False), ("Prometheus", (), False), ("Grafana", (), False),
    ("Datadog", (), False), ("Microservices", (), False), ("Git", (), True),
    # Design / product / business
    ("Figma", (), False), ("Sketch", (), True), ("Adobe XD", (), False), ("Photoshop", (), False),
    ("User Research", (), False), ("Wireframing", (), False), ("Prototyping", (), False),
    ("Jira", (), False), ("Confluence", (), False), ("Agile", (), True), ("Scrum", (), False),
    ("Kanban", (), False), ("Salesforce", (), False), ("HubSpot", (), False), ("SAP", (), False),
    ("SEO", (), False), ("SEM", (), False), ("Google Analytics", (), False), ("Google Ads", (), False),
    ("Product Strategy", (), False), ("Roadmapping", (), False), ("Stakeholder Management", (), False),
    ("Six Sigma", (), False), ("PMP", (), False), ("CPA", (), False), ("SOC 2", ("SOC2",), False),
    ("HIPAA", (), False), ("GDPR", (), False),
]
