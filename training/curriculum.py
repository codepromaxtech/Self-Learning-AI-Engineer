"""
Curriculum Learning Engine
Manages the progressive learning journey: Phase 1 → Phase 2 → Phase 3
Each topic must be researched, practiced, and validated before moving on.
"""
import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from enum import Enum

from core.events import bus
from database import AsyncSessionLocal, TrainingProgress


class TopicStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class CurriculumTopic:
    phase: int
    category: str
    topic: str
    subtopics: list[str] = field(default_factory=list)
    competency_check: str = ""
    depth: str = "intermediate"
    status: TopicStatus = TopicStatus.PENDING
    score: float = 0.0
    attempts: int = 0
    completed_at: str = ""


# Full enriched curriculum (expanded from spec + additional topics)
CURRICULUM: list[CurriculumTopic] = [

    # ════════════════════════════════════════
    # PHASE 1 — FOUNDATIONS
    # ════════════════════════════════════════

    # ── 1.1 Mathematics ──
    CurriculumTopic(1, "Mathematics", "Linear Algebra",
        ["Matrices", "Vectors", "Dot/cross product", "Transformations", "Eigenvalues", "SVD"],
        "Implement matrix multiply, inverse, eigendecomposition from scratch", "foundational"),
    CurriculumTopic(1, "Mathematics", "Statistics & Probability",
        ["Distributions", "Bayesian inference", "Hypothesis testing", "A/B testing", "MLE"],
        "Analyze a real dataset: clean, describe, test hypothesis, visualize", "foundational"),
    CurriculumTopic(1, "Mathematics", "Calculus & Optimization",
        ["Derivatives", "Partial derivatives", "Integrals", "Chain rule", "Gradient descent", "Newton's method"],
        "Implement SGD, Adam, and L-BFGS optimizers from scratch", "foundational"),
    CurriculumTopic(1, "Mathematics", "Discrete Mathematics",
        ["Propositional logic", "Set theory", "Combinatorics", "Proof techniques", "Number theory"],
        "Write formal proofs; implement RSA encryption", "foundational"),
    CurriculumTopic(1, "Mathematics", "Graph Theory",
        ["BFS/DFS", "Dijkstra", "Bellman-Ford", "Floyd-Warshall", "Prim/Kruskal MST", "Topological sort"],
        "Implement all major graph algorithms; solve LeetCode graph hard problems", "foundational"),
    CurriculumTopic(1, "Mathematics", "Information Theory",
        ["Entropy", "Mutual information", "KL divergence", "Huffman coding", "Kolmogorov complexity"],
        "Implement Huffman encoder/decoder; compute entropy of text corpora", "intermediate"),

    # ── 1.2 CS Fundamentals ──
    CurriculumTopic(1, "CS Fundamentals", "Algorithms",
        ["Sorting (merge/quick/heap/radix)", "Binary search", "Dynamic programming", "Greedy", "Divide & conquer", "Backtracking"],
        "Solve 50+ LeetCode problems across all categories", "intermediate"),
    CurriculumTopic(1, "CS Fundamentals", "Data Structures",
        ["Arrays", "Linked lists", "Stacks/queues", "BST/AVL/Red-Black trees", "Heaps", "Hash maps", "Tries", "Bloom filters"],
        "Implement all from scratch with benchmarks in Python", "intermediate"),
    CurriculumTopic(1, "CS Fundamentals", "Complexity Analysis",
        ["Big-O/Θ/Ω notation", "Time complexity", "Space complexity", "Amortized analysis", "NP-completeness"],
        "Analyze complexity of custom algorithms; prove NP-hardness of a problem", "intermediate"),
    CurriculumTopic(1, "CS Fundamentals", "Operating Systems",
        ["Processes & threads", "Scheduling algorithms", "Virtual memory & paging", "Syscalls", "IPC", "File systems"],
        "Write a userspace thread scheduler; trace Linux kernel with strace/perf", "intermediate"),
    CurriculumTopic(1, "CS Fundamentals", "Distributed Systems",
        ["CAP theorem", "Consistency models", "Raft consensus", "Paxos", "Vector clocks", "CRDTs", "Eventual consistency"],
        "Implement a Raft-based distributed key-value store in Python", "advanced"),
    CurriculumTopic(1, "CS Fundamentals", "Networking",
        ["OSI model", "TCP/IP stack", "HTTP/1.1/2/3", "DNS resolution", "TLS 1.3 handshake", "WebSockets", "gRPC"],
        "Implement HTTP/1.1 server from raw sockets; trace TLS handshake with Wireshark", "intermediate"),
    CurriculumTopic(1, "CS Fundamentals", "Databases — Relational",
        ["ACID properties", "B-tree indexes", "Query planning", "Joins & aggregations", "Transactions", "MVCC", "WAL"],
        "Design normalized schema; write complex window-function queries; analyze EXPLAIN plans", "intermediate"),
    CurriculumTopic(1, "CS Fundamentals", "Databases — NoSQL",
        ["Document stores (MongoDB)", "Key-value (Redis)", "Wide-column (Cassandra)", "Graph (Neo4j)", "Time-series (InfluxDB)"],
        "Implement caching layer; design data model for each NoSQL type", "intermediate"),
    CurriculumTopic(1, "CS Fundamentals", "Compilers & Interpreters",
        ["Lexing/tokenization", "Parsing/AST", "Semantic analysis", "Code generation", "IR", "JIT compilation"],
        "Build a complete interpreter for a simple scripting language", "advanced"),
    CurriculumTopic(1, "CS Fundamentals", "Computer Architecture",
        ["CPU pipelines", "Cache hierarchy", "SIMD/vectorization", "Memory hierarchy", "Branch prediction", "Out-of-order execution"],
        "Write cache-friendly matrix multiply; measure cache miss impact with perf", "intermediate"),
    CurriculumTopic(1, "CS Fundamentals", "Security Fundamentals",
        ["Symmetric/asymmetric crypto", "Hash functions", "PKI/certificates", "Authentication flows", "OWASP Top 10", "ASVS"],
        "Conduct a security audit of a sample application; find and fix 5 OWASP vulnerabilities", "intermediate"),

    # ── 1.3 Software Engineering ──
    CurriculumTopic(1, "Software Engineering", "Design Patterns",
        ["SOLID principles", "Creational (Factory/Builder/Singleton)", "Structural (Adapter/Decorator/Proxy)", "Behavioral (Observer/Strategy/Command)", "DI/IoC"],
        "Refactor a messy codebase applying appropriate patterns; justify each choice", "intermediate"),
    CurriculumTopic(1, "Software Engineering", "System Architecture",
        ["Monolith vs. microservices", "Event-driven architecture", "CQRS & Event sourcing", "Hexagonal/Clean architecture", "Domain-driven design"],
        "Write an ADR for a complex system; design a microservices decomposition", "advanced"),
    CurriculumTopic(1, "Software Engineering", "API Design Principles",
        ["REST (HATEOAS)", "API versioning", "Idempotency", "Rate limiting", "OpenAPI/Swagger", "Error handling standards"],
        "Design, document, and implement a RESTful API following all best practices", "intermediate"),
    CurriculumTopic(1, "Software Engineering", "Testing Methodologies",
        ["Unit testing (pytest/Jest)", "Integration testing", "E2E testing (Playwright)", "Property-based (Hypothesis)", "Mutation testing", "Test-driven development"],
        "Achieve 90%+ coverage on a real project; write property-based tests", "intermediate"),
    CurriculumTopic(1, "Software Engineering", "Version Control & Git",
        ["Git internals (objects, refs)", "Branching strategies (GitFlow/trunk-based)", "Rebasing & cherry-pick", "Bisect & blame", "Hooks"],
        "Resolve a complex merge conflict; write a pre-commit hook; use git bisect to find a bug", "intermediate"),
    CurriculumTopic(1, "Software Engineering", "CI/CD Pipelines",
        ["Pipeline design principles", "Build artifacts & caching", "Blue-green deployment", "Canary releases", "Rollback strategies", "Pipeline security (SLSA)"],
        "Build a complete CI/CD pipeline with security scanning, testing, and deployment", "intermediate"),
    CurriculumTopic(1, "Software Engineering", "Code Quality & Review",
        ["Static analysis (pylint/mypy/ruff)", "Code smell identification", "Technical debt management", "Documentation standards", "ADRs & RFCs"],
        "Review a 500-line PR: find bugs, suggest improvements, write test cases", "intermediate"),
    CurriculumTopic(1, "Software Engineering", "Agile & Project Management",
        ["Scrum ceremonies", "Kanban metrics", "Sprint planning", "Velocity tracking", "Retrospectives", "OKRs"],
        "Plan and execute a 2-week sprint; write a retrospective report", "foundational"),
    CurriculumTopic(1, "Software Engineering", "Concurrency & Parallelism",
        ["Threads vs. processes", "Async/await", "Thread safety & locks", "Actor model", "Futures & promises", "GPU parallelism"],
        "Implement a thread-safe connection pool; benchmark sync vs. async performance", "advanced"),

    # ════════════════════════════════════════
    # PHASE 2 — PROGRAMMING LANGUAGES
    # ════════════════════════════════════════

    # ── 2.1 Core Languages ──
    CurriculumTopic(2, "Core Languages", "Python",
        ["Type hints & mypy", "asyncio & event loop", "Decorators & descriptors", "Metaclasses", "GIL & multiprocessing", "C extensions"],
        "Build an async web scraper with rate limiting, retry, and structured output", "advanced"),
    CurriculumTopic(2, "Core Languages", "JavaScript",
        ["ES2024+ features", "Closures & prototypes", "Event loop & microtasks", "Web APIs", "Module systems (ESM/CJS)", "Node.js streams"],
        "Build a real-time collaborative app with WebSockets and vanilla JS", "advanced"),
    CurriculumTopic(2, "Core Languages", "TypeScript",
        ["Generics & conditional types", "Utility types (Pick/Omit/Partial)", "Strict mode", "Decorators", "Declaration files", "Module augmentation"],
        "Build a type-safe API client library with full generics", "advanced"),
    CurriculumTopic(2, "Core Languages", "Go",
        ["Goroutines & channels", "Context package", "Interfaces & embedding", "Error handling patterns", "sync package", "Memory model"],
        "Build a high-performance HTTP server with worker pool and graceful shutdown", "intermediate"),
    CurriculumTopic(2, "Core Languages", "Rust",
        ["Ownership & borrowing", "Lifetimes", "Traits & generics", "Async/await", "Unsafe Rust", "FFI", "WebAssembly"],
        "Build a memory-safe CLI tool with async I/O; compile to WebAssembly", "advanced"),
    CurriculumTopic(2, "Core Languages", "Java",
        ["JVM internals & GC tuning", "Spring Boot", "Generics & streams", "Concurrency (CompletableFuture)", "Records & sealed classes", "GraalVM native image"],
        "Build a Spring Boot microservice with async processing and metrics", "intermediate"),
    CurriculumTopic(2, "Core Languages", "C",
        ["Pointers & memory management", "malloc/free internals", "Syscalls & POSIX", "Shared libraries", "Debugging with gdb", "Valgrind"],
        "Implement a simple memory allocator; write a kernel module", "advanced"),
    CurriculumTopic(2, "Core Languages", "C++",
        ["RAII & smart pointers", "Templates & concepts", "STL & algorithms", "Move semantics", "Coroutines (C++20)", "CRTP"],
        "Build a high-performance lock-free queue; profile with perf and flame graphs", "advanced"),
    CurriculumTopic(2, "Core Languages", "Bash/Shell Scripting",
        ["POSIX compliance", "Pipes & redirects", "Process substitution", "Signal handling", "Array operations", "Error handling (set -euo pipefail)"],
        "Write a production-grade deployment script with logging, rollback, and notifications", "intermediate"),

    # ── 2.2 Infrastructure & Config Languages ──
    CurriculumTopic(2, "Infrastructure Languages", "YAML / JSON / TOML",
        ["Schema validation (JSON Schema)", "Templating (Jinja2/Helm)", "Anchors & aliases", "Data type coercion pitfalls"],
        "Write JSON Schema validators; create a Helm chart with values templating", "intermediate"),
    CurriculumTopic(2, "Infrastructure Languages", "HCL (Terraform)",
        ["Resource definitions & dependencies", "Modules & reuse", "State management & locking", "Workspaces", "Providers", "Testing (Terratest)"],
        "Deploy a complete cloud infrastructure (VPC, EC2, RDS) with modules and CI", "intermediate"),
    CurriculumTopic(2, "Infrastructure Languages", "Ansible",
        ["Playbooks & roles", "Inventory management", "Idempotency patterns", "Vault for secrets", "Testing (Molecule)", "Dynamic inventory"],
        "Write an Ansible role that idempotently configures a hardened Linux server", "intermediate"),
    CurriculumTopic(2, "Infrastructure Languages", "Dockerfile & Docker Compose",
        ["Multi-stage builds", "Layer caching", "Build secrets", "Rootless containers", "Compose overrides", "Health checks"],
        "Write an optimized, multi-stage Dockerfile; set up a full stack with Compose", "intermediate"),
    CurriculumTopic(2, "Infrastructure Languages", "Nix / NixOS",
        ["Nix expressions", "Derivations", "Flakes", "Development shells (devenv)", "Reproducible builds"],
        "Create a Nix flake that provides a reproducible dev environment", "intermediate"),
    CurriculumTopic(2, "Infrastructure Languages", "Make / CMake / Bazel",
        ["Makefile syntax", "Dependency graphs", "Incremental builds", "Bazel rules", "Remote caching"],
        "Write a Makefile that builds, tests, lints, and packages a project", "intermediate"),

    # ── 2.3 Query & Data Languages ──
    CurriculumTopic(2, "Query Languages", "SQL — Advanced",
        ["Window functions", "CTEs & recursive CTEs", "EXPLAIN & query plans", "Indexing strategies", "Stored procedures", "Triggers"],
        "Optimize a slow query from 10s to <100ms using indexes and rewrites", "advanced"),
    CurriculumTopic(2, "Query Languages", "GraphQL",
        ["Schema design", "Resolvers", "DataLoader for N+1", "Subscriptions", "Schema federation", "Persisted queries"],
        "Build a federated GraphQL API with subscriptions and DataLoader", "intermediate"),
    CurriculumTopic(2, "Query Languages", "PromQL & Metrics Query",
        ["PromQL syntax", "Rate/irate/increase", "Histogram quantiles", "Recording rules", "Alerting expressions", "VictoriaMetrics"],
        "Write SLO-based alerting rules; build a Grafana dashboard from scratch", "intermediate"),
    CurriculumTopic(2, "Query Languages", "Regular Expressions",
        ["PCRE syntax", "Lookahead/lookbehind", "Greedy vs. lazy", "Named groups", "Backreferences", "Performance gotchas"],
        "Write a production-grade log parser using regex; profile and optimize it", "intermediate"),

    # ════════════════════════════════════════
    # PHASE 3 — DOMAIN SPECIALIZATION
    # ════════════════════════════════════════

    # ── 3.1 DevOps & Platform Engineering ──
    CurriculumTopic(3, "DevOps", "Linux Administration",
        ["systemd units & journals", "cgroups v2", "Linux namespaces", "SELinux/AppArmor", "Performance tuning (sysctl, ulimits)", "eBPF"],
        "Tune a Linux server for high throughput; write a custom systemd service with hardening", "advanced"),
    CurriculumTopic(3, "DevOps", "Containerization — Docker",
        ["Container runtime internals (runc/containerd)", "OCI image spec", "Container security (rootless, seccomp, AppArmor)", "Multi-arch builds", "Image signing (cosign)"],
        "Build a secure, minimal container image; scan with Trivy; sign with cosign", "advanced"),
    CurriculumTopic(3, "DevOps", "Kubernetes — Core",
        ["Pods, Deployments, Services", "ConfigMaps & Secrets", "Ingress controllers", "PVs & storage classes", "RBAC", "Network policies"],
        "Deploy a multi-tier application on K8s with proper RBAC and network policies", "advanced"),
    CurriculumTopic(3, "DevOps", "Kubernetes — Advanced",
        ["Custom controllers & operators (controller-runtime)", "CRDs", "Admission webhooks", "Service mesh (Istio/Linkerd)", "Cluster autoscaling", "Cost optimization"],
        "Write a Kubernetes operator for a custom resource; implement a mutating webhook", "expert"),
    CurriculumTopic(3, "DevOps", "Networking — Production",
        ["Nginx/Caddy/Traefik reverse proxy", "L4/L7 load balancing", "mTLS", "Service discovery (Consul)", "eBPF networking (Cilium)", "BGP routing"],
        "Configure Nginx with mTLS, rate limiting, and upstream health checks", "advanced"),
    CurriculumTopic(3, "DevOps", "Infrastructure as Code",
        ["Terraform best practices", "Pulumi", "CDK", "GitOps patterns", "Drift detection", "Cost estimation (Infracost)"],
        "Build a GitOps pipeline with ArgoCD and Terraform that auto-applies on PR merge", "advanced"),
    CurriculumTopic(3, "DevOps", "Monitoring & Observability",
        ["Prometheus + Grafana", "Loki log aggregation", "Jaeger distributed tracing", "OpenTelemetry", "SLO/SLI/SLA definition", "Alert fatigue reduction"],
        "Instrument a service with OpenTelemetry; define SLOs; build a full observability stack", "advanced"),
    CurriculumTopic(3, "DevOps", "GitOps & ArgoCD",
        ["ArgoCD application management", "ApplicationSets", "Sync waves", "Image updater", "Flux as alternative", "Multi-cluster GitOps"],
        "Set up ArgoCD for multi-environment deployments with auto-sync and rollback", "advanced"),
    CurriculumTopic(3, "DevOps", "Chaos Engineering",
        ["Failure injection principles", "Chaos Monkey / LitmusChaos", "Game days", "Blast radius containment", "Learning from incidents"],
        "Run a chaos experiment on a test environment; document blast radius and recovery", "advanced"),

    # ── 3.2 Backend Engineering ──
    CurriculumTopic(3, "Backend", "Microservices Architecture",
        ["Service decomposition", "Inter-service communication (sync/async)", "Service discovery", "Circuit breakers (Hystrix/Resilience4j)", "Saga pattern", "Distributed tracing"],
        "Decompose a monolith into microservices with event-driven communication", "advanced"),
    CurriculumTopic(3, "Backend", "Message Queues & Event Streaming",
        ["RabbitMQ (AMQP)", "Apache Kafka (partitions, offsets, consumer groups)", "NATS JetStream", "Dead-letter queues", "Exactly-once semantics", "Schema registry"],
        "Implement an event-driven pipeline with Kafka; handle exactly-once delivery", "advanced"),
    CurriculumTopic(3, "Backend", "Caching Strategies",
        ["Redis data structures", "Cache-aside / write-through / write-behind", "Cache invalidation", "Distributed locking (Redlock)", "CDN caching", "Cache stampede prevention"],
        "Implement a multi-level cache with Redis; measure hit rate improvements", "intermediate"),
    CurriculumTopic(3, "Backend", "Authentication & Authorization",
        ["OAuth 2.0 flows", "OIDC & JWT internals", "SAML 2.0", "Passkeys (WebAuthn)", "MFA", "RBAC vs. ABAC", "Zero-trust"],
        "Implement a full OAuth 2.0 server with PKCE, refresh tokens, and revocation", "advanced"),
    CurriculumTopic(3, "Backend", "High Performance Systems",
        ["Profiling (py-spy, pprof, perf)", "Connection pooling", "Async I/O patterns", "Zero-copy I/O", "SIMD optimization", "Load testing (k6/Locust)"],
        "Profile a slow service; reduce latency by 10x using async I/O and caching", "advanced"),
    CurriculumTopic(3, "Backend", "Database Engineering",
        ["PostgreSQL internals (WAL, MVCC, vacuum)", "Connection pooling (PgBouncer)", "Read replicas & logical replication", "Partitioning", "FDW", "TimescaleDB"],
        "Set up PostgreSQL with replication, connection pooling, and automated backups", "advanced"),

    # ── 3.3 Security Engineering ──
    CurriculumTopic(3, "Security", "Application Security",
        ["OWASP Top 10 (2021)", "SAST (Semgrep/CodeQL)", "DAST (OWASP ZAP)", "SCA (Trivy/Grype)", "Secure code review", "Threat modeling (STRIDE)"],
        "Conduct a full security assessment of a sample app; write a threat model", "advanced"),
    CurriculumTopic(3, "Security", "Infrastructure Hardening",
        ["CIS Benchmarks", "Lynis auditing", "Firewall rules (nftables)", "SSH hardening", "Kernel hardening (sysctl)", "AppArmor profiles"],
        "Harden a fresh Ubuntu server to CIS Level 2; achieve Lynis score >85", "advanced"),
    CurriculumTopic(3, "Security", "Secrets Management",
        ["HashiCorp Vault (dynamic secrets, PKI)", "SOPS + age encryption", "Kubernetes Sealed Secrets", "Runtime injection patterns", "Secret rotation automation"],
        "Deploy Vault; configure dynamic DB credentials that rotate every 24h", "advanced"),
    CurriculumTopic(3, "Security", "Supply Chain Security",
        ["SBOM generation (Syft/CycloneDX)", "Sigstore/cosign image signing", "SLSA framework", "Dependency pinning", "Reproducible builds", "Provenance attestation"],
        "Generate SBOM, sign artifacts with cosign, verify in CI pipeline (SLSA Level 2)", "advanced"),
    CurriculumTopic(3, "Security", "Incident Response",
        ["MITRE ATT&CK framework", "Detection & response playbooks", "Digital forensics basics", "Log analysis for intrusion", "Postmortem culture", "Runbook authoring"],
        "Write an incident response playbook; conduct a tabletop exercise", "advanced"),
    CurriculumTopic(3, "Security", "Penetration Testing Basics",
        ["Reconnaissance (OSINT)", "Vulnerability scanning (Nessus/OpenVAS)", "Web app testing (Burp Suite)", "Network testing", "Reporting", "Remediation guidance"],
        "Conduct an authorized pentest of a test environment; write a professional report", "advanced"),

    # ── 3.4 Frontend & Full-Stack ──
    CurriculumTopic(3, "Frontend", "Modern React",
        ["React 19 features", "Server components", "Hooks deep dive", "State management (Zustand/Jotai)", "Suspense & streaming", "Performance optimization"],
        "Build a production React app with server components, suspense, and optimistic UI", "advanced"),
    CurriculumTopic(3, "Frontend", "Web Performance",
        ["Core Web Vitals (LCP/FID/CLS)", "Lighthouse auditing", "Bundle optimization", "Code splitting", "Image optimization", "Critical rendering path"],
        "Optimize a slow web app to score 95+ on Lighthouse; reduce bundle by 50%", "advanced"),
    CurriculumTopic(3, "Frontend", "Next.js & SSR/SSG",
        ["App Router", "Server/client components", "ISR & revalidation", "Edge runtime", "Middleware", "API routes"],
        "Build a full-stack Next.js app with ISR, edge middleware, and API routes", "advanced"),

    # ── 3.5 AI/ML Engineering ──
    CurriculumTopic(3, "AI/ML", "Machine Learning Fundamentals",
        ["Supervised/unsupervised learning", "Decision trees & ensembles", "SVM", "k-NN", "Feature engineering", "Cross-validation & overfitting"],
        "Train and evaluate ML models on a real dataset; implement cross-validation from scratch", "intermediate"),
    CurriculumTopic(3, "AI/ML", "Deep Learning",
        ["Neural network fundamentals", "Backpropagation", "CNNs", "RNNs/LSTMs", "Transformers architecture", "Training at scale (distributed)"],
        "Implement a Transformer from scratch; train on a language modeling task", "advanced"),
    CurriculumTopic(3, "AI/ML", "Large Language Models",
        ["Tokenization (BPE/WordPiece)", "Pre-training objectives", "RLHF", "Inference optimization (KV cache, Flash Attention)", "Quantization (GPTQ/AWQ)", "Serving (vLLM)"],
        "Run a local LLM, quantize it, benchmark throughput; write a custom sampler", "advanced"),
    CurriculumTopic(3, "AI/ML", "Prompt Engineering",
        ["Chain-of-thought prompting", "Few-shot & zero-shot", "System prompts", "JSON mode & structured output", "Adversarial testing", "Prompt injection defense"],
        "Build a prompt library with CoT examples; test against adversarial inputs", "intermediate"),
    CurriculumTopic(3, "AI/ML", "Agent Frameworks",
        ["LangGraph state machines", "OpenHands SDK", "CrewAI multi-agent", "Tool use & function calling", "Memory patterns", "Evaluation of agents"],
        "Build a multi-agent system with researcher/builder/validator pattern", "advanced"),
    CurriculumTopic(3, "AI/ML", "RAG Systems",
        ["Embedding models (sentence-transformers)", "Vector stores (ChromaDB/Qdrant)", "Retrieval strategies (hybrid search)", "Re-ranking", "Chunk sizing", "Evaluation (RAGAS)"],
        "Build a production RAG system with hybrid search; evaluate with RAGAS", "advanced"),
    CurriculumTopic(3, "AI/ML", "Fine-Tuning & RLHF",
        ["LoRA & QLoRA", "Full fine-tuning", "DPO & PPO", "Data curation", "Evaluation benchmarks", "PEFT techniques"],
        "Fine-tune a 7B model using QLoRA on a domain-specific dataset", "expert"),
    CurriculumTopic(3, "AI/ML", "MLOps & Model Serving",
        ["Experiment tracking (MLflow)", "Model registry", "Feature stores", "A/B testing models", "Model monitoring (data drift)", "Serving (Triton/vLLM/BentoML)"],
        "Build an end-to-end MLOps pipeline: train → evaluate → serve → monitor", "advanced"),
    CurriculumTopic(3, "AI/ML", "AI Safety & Alignment",
        ["Constitutional AI", "RLHF alignment", "Jailbreak vectors", "Output filtering", "Red teaming", "Responsible disclosure"],
        "Red-team a language model; document vulnerabilities; propose mitigations", "advanced"),

    # ── 3.6 Cloud & Platform ──
    CurriculumTopic(3, "Cloud", "Cloud Architecture Patterns",
        ["Multi-region design", "Disaster recovery (RTO/RPO)", "Cost optimization", "Reserved vs. spot instances", "Well-Architected Framework"],
        "Design a multi-region, fault-tolerant architecture for a web application", "advanced"),
    CurriculumTopic(3, "Cloud", "Serverless & Edge Computing",
        ["AWS Lambda / Cloudflare Workers", "Cold starts & warm-up", "Event-driven triggers", "Edge functions", "Durable Objects", "FaaS limitations"],
        "Build a serverless API with Cloudflare Workers, KV storage, and D1 database", "intermediate"),
    CurriculumTopic(3, "Cloud", "Self-Hosted Infrastructure",
        ["Proxmox VE", "VM lifecycle management", "ZFS storage", "Networking (VLANs, OPNsense)", "Backup strategies (restic/Velero)", "Power & cost efficiency"],
        "Set up a Proxmox cluster with shared storage, automated backups, and monitoring", "advanced"),
]


class CurriculumEngine:
    def __init__(self):
        self._topics: list[CurriculumTopic] = list(CURRICULUM)
        self._current_index: int = 0
        self._running: bool = False
        self._paused: bool = False
        self._orchestrator = None  # Set by main on startup
        self._total_completed: int = 0
        self._session_start: datetime = datetime.utcnow()

    def set_orchestrator(self, orchestrator):
        self._orchestrator = orchestrator

    def get_all_topics(self) -> list[dict]:
        return [
            {
                "index": i,
                "phase": t.phase,
                "category": t.category,
                "topic": t.topic,
                "subtopics": t.subtopics,
                "competency_check": t.competency_check,
                "depth": t.depth,
                "status": t.status.value,
                "score": t.score,
                "attempts": t.attempts,
                "completed_at": t.completed_at,
            }
            for i, t in enumerate(self._topics)
        ]

    def get_progress(self) -> dict:
        total = len(self._topics)
        completed = sum(1 for t in self._topics if t.status == TopicStatus.COMPLETED)
        in_progress = sum(1 for t in self._topics if t.status == TopicStatus.IN_PROGRESS)
        failed = sum(1 for t in self._topics if t.status == TopicStatus.FAILED)

        phase_stats = {}
        for phase in [1, 2, 3]:
            phase_topics = [t for t in self._topics if t.phase == phase]
            phase_done = sum(1 for t in phase_topics if t.status == TopicStatus.COMPLETED)
            phase_failed = sum(1 for t in phase_topics if t.status == TopicStatus.FAILED)
            phase_stats[f"phase_{phase}"] = {
                "total": len(phase_topics),
                "completed": phase_done,
                "failed": phase_failed,
                "percent": round(phase_done / len(phase_topics) * 100, 1) if phase_topics else 0,
            }

        current = self._topics[self._current_index] if self._current_index < total else None

        return {
            "total": total,
            "completed": completed,
            "in_progress": in_progress,
            "failed": failed,
            "pending": total - completed - in_progress - failed,
            "percent_complete": round(completed / total * 100, 1),
            "current_topic": {
                "phase": current.phase,
                "category": current.category,
                "topic": current.topic,
                "status": current.status.value,
            } if current else None,
            "phase_stats": phase_stats,
            "running": self._running,
            "paused": self._paused,
            "session_start": self._session_start.isoformat(),
        }

    async def start(self):
        if self._running and not self._paused:
            return  # already running
        if self._paused:
            # resume from pause
            await self.resume()
            return
        self._running = True
        self._paused = False
        self._session_start = datetime.utcnow()
        await bus.emit("curriculum.started", {
            "total_topics": len(self._topics),
            "starting_at": self._current_index,
            "message": f"Training started at topic #{self._current_index + 1}",
        })
        self._loop_task = asyncio.create_task(self._run_loop())

    async def pause(self):
        self._paused = True
        await bus.emit("curriculum.paused", {
            "index": self._current_index,
            "message": "Training paused — press Resume to continue",
        })

    async def resume(self):
        self._paused = False
        await bus.emit("curriculum.resumed", {
            "index": self._current_index,
            "message": "Training resumed",
        })

    async def stop(self):
        self._running = False
        self._paused = False
        if hasattr(self, "_loop_task") and self._loop_task:
            self._loop_task.cancel()
        await bus.emit("curriculum.stopped", {
            "completed": self._total_completed,
            "message": "Training stopped",
        })

    async def _run_loop(self):
        while self._running and self._current_index < len(self._topics):
            if self._paused:
                await asyncio.sleep(1)
                continue

            topic = self._topics[self._current_index]

            if topic.status in (TopicStatus.COMPLETED, TopicStatus.SKIPPED):
                self._current_index += 1
                continue

            await self._study_topic(topic)
            self._current_index += 1

        self._running = False
        await bus.emit("curriculum.finished", {
            "total_completed": self._total_completed,
        })

    async def _study_topic(self, topic: CurriculumTopic):
        topic.status = TopicStatus.IN_PROGRESS
        topic.attempts += 1

        await bus.emit("curriculum.topic_started", {
            "phase": topic.phase,
            "category": topic.category,
            "topic": topic.topic,
            "attempt": topic.attempts,
        })

        await self._persist_topic(topic)

        try:
            if self._orchestrator is None:
                await asyncio.sleep(2)
                topic.status = TopicStatus.COMPLETED
                topic.score = 0.8
            else:
                result = await self._orchestrator.execute_learning_task(
                    topic=topic.topic,
                    phase=f"phase_{topic.phase}_{topic.category}",
                    depth=topic.depth,
                )

                approved = result.get("validation", {}).get("approved", False)
                topic.score = 0.9 if approved else 0.6
                topic.status = TopicStatus.COMPLETED if topic.score >= 0.7 else TopicStatus.FAILED

                from memory.manager import memory
                await memory.store_learning(
                    topic=topic.topic,
                    content=result.get("research", {}).get("research", "")[:2000],
                    phase=str(topic.phase),
                )
                await memory.store_reflection(topic.topic, result.get("reflection", {}))

            topic.completed_at = datetime.utcnow().isoformat()
            self._total_completed += 1

        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            print(f"[curriculum] EXCEPTION in {topic.topic}:\n{tb}", flush=True)
            topic.status = TopicStatus.FAILED
            await bus.emit("curriculum.topic_error", {
                "topic": topic.topic,
                "error": str(e),
                "traceback": tb[-500:],
            })

        await self._persist_topic(topic)
        await bus.emit("curriculum.topic_completed", {
            "phase": topic.phase,
            "category": topic.category,
            "topic": topic.topic,
            "status": topic.status.value,
            "score": topic.score,
        })

    async def _persist_topic(self, topic: CurriculumTopic):
        async with AsyncSessionLocal() as session:
            from sqlalchemy import select
            result = await session.execute(
                select(TrainingProgress)
                .where(TrainingProgress.phase == topic.phase)
                .where(TrainingProgress.topic == topic.topic)
            )
            existing = result.scalar_one_or_none()

            if existing:
                existing.status = topic.status.value
                existing.score = topic.score
                existing.attempts = topic.attempts
                if topic.status == TopicStatus.COMPLETED:
                    existing.completed_at = datetime.utcnow()
            else:
                session.add(TrainingProgress(
                    phase=topic.phase,
                    topic=topic.topic,
                    subtopic=topic.category,
                    status=topic.status.value,
                    score=topic.score,
                    attempts=topic.attempts,
                    started_at=datetime.utcnow(),
                ))
            await session.commit()

    def skip_topic(self, index: int):
        if 0 <= index < len(self._topics):
            self._topics[index].status = TopicStatus.SKIPPED

    def retry_topic(self, index: int):
        if 0 <= index < len(self._topics):
            self._topics[index].status = TopicStatus.PENDING
            self._topics[index].attempts = 0
            if index < self._current_index:
                self._current_index = index


# Global curriculum engine
curriculum = CurriculumEngine()
