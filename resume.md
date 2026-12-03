Tahseen Morshed
Software Engineer Profile
Software Engineer with 3 years' experience building and supporting production software in enterprise and startup teams, from Java services and C++ encryption modules for IBM mainframe products used by banks, to a C# and ASP.NET Core SaaS back end on AWS. Owns work across the full software development lifecycle, from gathering requirements and designing solutions to building, testing, deploying and supporting enterprise applications. Proposes improvements teams adopt, including a Python test framework that saves hours per release and a diagnostics tooling now used by support teams.
Key Software Engineering Skills
Backend development: Design and build REST APIs in Java and Spring Boot and in C# and ASP.NET Core, with DTO-based contracts, JWT authentication, request validation, pagination and OpenAPI documentation, using Spring Data JPA and Entity Framework Core.
Software architecture: Restructured a production SaaS backend into a modular monolith with per-module database schemas and no circular dependencies; compare design options on resilience, recoverability, scale, effort and cost, and prototype designs for team review.
Full-stack web development: Contribute across all layers of a production multi-tenant SaaS: a Next.js, React and TypeScript frontend, an ASP.NET Core API on PostgreSQL, and AWS infrastructure.
Databases and SQL: Design relational data models in PostgreSQL and IBM Db2 through EF Core and JPA, and write and tune complex SQL using query plans and indexing.
Integrations: REST APIs designed with the frontend team, a Db2 agent application over WebSocket and JSON-RPC, a third-party AI service bridged into streaming responses, JDBC connections to IBM Db2, and AWS Cognito authentication.
Cloud and DevOps: Contribute to production AWS infrastructure for a SaaS platform, with ECS Fargate and RDS defined in AWS CDK and GitHub Actions CI/CD.
Production support: Level-3 escalation point and first point of contact for production issues, finding root causes through logs, configuration and source code; built application logging with request correlation IDs, SQL audit lines and rolling log files; test configuration changes before deployment.
AI-assisted development: Build with Claude Code daily in a plan, implement and review workflow: plan mode before any change, skills files that set conventions for security, endpoint design, logging and database access, and hooks that block risky actions and format code automatically; shared the setup with the team, and review and test every change before merge.
Tech stack: Java, C#, TypeScript, JavaScript, Python, SQL, C++, C, Bash | Frontend: React, Next.js | Backend: Spring Boot, ASP.NET Core, EF Core, FastAPI | Databases: PostgreSQL, IBM Db2, H2, MySQL, SQLite | Cloud and DevOps: AWS, Docker, Jenkins, GitHub Actions | Tools: Git, Bitbucket, Jira, Confluence, Maven, Gradle | Mainframe: IBM z/OS, JCL | AI: Claude Code, RAG, LLM integration
Professional Experience
FULL-STACK SOFTWARE ENGINEER	Sep 2026 - Present
SOLV AI – Perth, Australia
Solv AI is an early-stage startup building ClassFlow, a multi-tenant SaaS platform that primary-school teachers use to manage classrooms, students, assessments and teaching resources. It’s live in production.
ClassFlow – TypeScript, React, Next.js, C#, ASP.NET Core, AWS, PostgreSQL	
Key Responsibilities:
Develop features across all layers of a production multi-tenant SaaS platform: a Next.js 16, React 19 and TypeScript frontend, an ASP.NET Core 10 REST API on PostgreSQL, and AWS infrastructure defined in CDK.
Work in a team of 4 developers through pull requests, with GitHub Actions running linting, type checks and tests on every PR, and infrastructure changes reviewed as plan diffs before deployment.
Key Highlights:
Multi-tenancy: Isolated each school’s data with EF Core interceptors and global query filters that stamp and filter every record by tenant.
Authentication: Integrated AWS Cognito sign-in with JWT validation in the API and automatic account creation on first login.
Architecture redesign: Restructured the ASP.NET Core backend into a modular monolith using domain-driven design, with modules drawn around bounded contexts that each own their database schema and have no circular dependencies. Features are now built and tested in isolation, with faster test runs and fewer merge conflicts.

SOFTWARE ENGINEER	Feb 2024 - Oct 2026
21CS – Perth, Australia · Promoted from Graduate Software Engineer to Software Engineer in February 2025
21CS is a global technology company developing IBM Z Mainframe software for mission-critical enterprise operations. 
Web Application Development – Java, Spring Boot	Oct 2025 - Oct 2026
Key Responsibilities:
Design and build the Java and Spring Boot backend of an enterprise analytics platform, evaluating design trade-offs across resilience, recoverability and scale, prototyping designs for product manager and team review, and agreeing API contracts with the frontend team.
Sole owner of the application’s IBM z/OS deployment, deploying releases from CI/CD build artifacts to Apache Tomcat; first point of contact for the engineers and testers who depend on it, triaging and resolving their issues, guiding testers on z/OS-specific scenarios and coordinating with the overseas team that builds the Linux and Windows versions.
Document components, architecture, database design and API endpoints in Confluence, and write root-cause reports for client issues.
Key Highlights:
Performance optimisation: Built a load-testing tool and used it to find memory issues degrading the web application under concurrent load; resolving them raised throughput from 6 to 27 iterations per second at 50 concurrent users and cut memory-related errors from around 80 to zero.
Database connection design: Proposed replacing per-request connections to the IBM Db2 database with a tuned connection pool, explaining the trade-offs to management. Built and tested the change, making queries about 3.3× faster at 100 concurrent users.
AI chatbot integration: Bridged a polling-only AI service into SSE streaming endpoints so users see chatbot responses as they are generated.
Chatbot operator controls: Raised and delivered operator controls that let users add, update and switch between AI instances, which previously had to be deleted and re-created to make any change.
z/OS problem solving: Resolved z/OS-only failures with system programmers and security administrators, tracing encrypted database connections that failed on systems without cryptographic hardware through ICSF errors in the system log, and identifying the access the application needed when security policies blocked its database connections.

Data Engines and Production Support – Java	Oct 2025 - Oct 2026
Key Responsibilities:
Maintained and enhanced the multi-threaded, hub-and-spoke Java data engines behind IBM Z Performance and Capacity Analytics, an inherited codebase that collects performance data from every mainframe system in near real time. 
Served as Level-3 escalation point for critical production incidents from clients worldwide, tracing root causes such as deadlocks and race conditions through logs, thread dumps and source code, writing root-cause reports and explaining findings and fixes to technical and non-technical stakeholders.
Key Highlights:
Support process improvement: Proposed and shipped a runtime command that changes the data engines’ log level without a restart, after customers resisted restarting production systems to capture detailed logs; support now asks customers to switch on detailed logging, reproduce the issue and send the logs.

Encryption Modules – C++, Python	Feb 2024 - Oct 2025
Key Responsibilities:
Designed and developed C++ encryption and access-control modules integrating with z/OS operating-system security for banks and financial institutions, and wrote and tuned complex SQL on IBM Db2.
Key Highlights:
Test automation: Built a Python testing framework after finding every release relied on manual checks, scoping it with QA and engineers to fit their process; it runs the encryption modules as mainframe batch jobs and checks the results in Db2 with SQL, runs hundreds of test cases and saves hours of manual work across the team.
Failure recovery: Designed recovery logic for interrupted key rotation in the encryption system, using write-ahead logging and dataset footer markers so the C++ recovery routine detects an incomplete write on restart and rolls back to the last consistent state.
Developer workflow: Built an SSH-based workflow, adopted by the whole team, that lets developers edit code locally on Linux and compile and run it on z/OS automatically, converting file encodings on the way.

SOFTWARE ENGINEER INTERN	Jul 2023 - Jan 2024
21CS – Perth, Australia
Developed a language processor in C with Bison and Flex for IBM Z JCL Expert, an IBM product that verifies Job Control Language before jobs run on the mainframe.
Key Software Engineering Projects
Job Listing Evaluator (Python, FastAPI, TypeScript, React) 
Personal project – github.com/tahseenmorshed/Job-Searcher
A full-stack tool that scrapes job boards, scores each listing against a candidate’s experience and preferences, and shows suitable roles with a rating. 
Workflow automation and API integration: Built a Python and FastAPI pipeline that collects listings through the Apify API and classifies and rates each one through the Claude and Jev APIs, with results shown in a React and TypeScript interface.
Technology evaluation: Tested several AI models on the same listings and tuned prompts for each. Pairing Claude Haiku with Jev, a decision model that returns scores instead of text, gave results similar to Claude Sonnet's at 99.3% lower cost per listing.
Performance redesign: Redesigned the pipeline to process listings concurrently instead of one at a time, making a run of 800 listings about 7× faster.
Qualifications
Bachelor of Computing (Software Engineering) │ Curtin University, Perth WA	2020 - 2023
AWS Certified Cloud Practitioner │ Amazon Web Services	In progress (expected Dec 2026)
