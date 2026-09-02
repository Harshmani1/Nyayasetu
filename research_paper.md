# NyayaSetu: A Retrieval-Augmented Legal Assistance System for Indian Citizens

## Abstract

This paper presents NyayaSetu, a legal assistance and information system designed to help Indian citizens access relevant legal guidance, public-benefit information, and rights-related knowledge in a simple and understandable format. The system combines a responsive frontend, a FastAPI backend, and a retrieval-augmented generation (RAG) pipeline that searches legal documents and returns grounded answers with source references. The system is intentionally designed for accessibility, low technical barrier, and practical usefulness in everyday legal queries such as tenant rights, consumer complaints, government schemes, and RTI-related guidance.

NyayaSetu is built as a hybrid system: it uses TF-IDF retrieval for fast local search and supports optional OpenAI or Ollama-enabled enhancement when an external model is available. The project demonstrates how public-interest legal information can be organized into a searchable knowledge base, delivered through a modern web interface, and presented in a way that encourages citizen awareness while remaining transparent about its limitations. The research contribution is not a replacement for legal professionals but a decision-support and educational platform that reduces the gap between citizens and legal information.

## Keywords

Legal technology, access to justice, retrieval-augmented generation, Indian legal information, citizen services, TF-IDF, FastAPI, React, public-interest technology.

## 1. Introduction

Access to legal information remains a significant challenge for many citizens in India. Legal issues often involve uncertainty, complex terminology, and difficulty in identifying the right documents or procedures. Many individuals do not know which legal rights apply to their situation, what documents are needed, or where to search for relevant authority. This gap is particularly acute for people with limited legal literacy, limited resources, or limited access to formal legal services.

The project NyayaSetu addresses this challenge by building a digital legal guidance system that makes legal information more accessible. The name NyayaSetu, meaning “bridge to justice,” reflects the project’s purpose: to connect citizens with legally relevant information and practical next steps. It provides a conversational assistant that can answer legal questions using a curated corpus of Indian legal documents, including rights related to tenancy, consumer protection, RTI, and public welfare schemes.

The system is not designed to replace lawyers. Instead, it acts as a guided legal information assistant that supports knowledge access, document understanding, and question answering in a user-friendly interface. By combining retrieval techniques with source-grounded responses, NyayaSetu helps users explore legal information with more confidence and transparency.

## 2. Problem Statement and Motivation

Traditional legal information channels are often fragmented. Citizens may rely on scattered websites, informal advice, or incomplete documents. This can result in misinformation, delayed action, or confusion about rights and procedures. The problem is particularly serious in domains such as tenancy disputes, consumer grievances, welfare eligibility, and public-information requests where citizens often need timely guidance but lack access to reliable legal resources.

Many existing legal technology solutions are expensive, specialized, or difficult to use for the general public. In contrast, NyayaSetu focuses on a practical and low-friction design: a web-based interface, natural-language queries, grounded responses, and source citations. This makes the system suitable for educational and advisory use, especially in multilingual and resource-constrained settings.

The motivation for the project is to demonstrate that an accessible AI-driven legal assistant can support public understanding of rights and procedures using local, transparent, and domain-specific data sources. The project addresses both technological and societal goals: to improve information access and to foster greater legal awareness.

## 3. Objectives

The main objectives of the project are as follows:

1. To build a legal guidance system tailored to Indian citizens.
2. To provide a searchable and context-aware legal knowledge base.
3. To improve accessibility using a simple web interface and natural-language interaction.
4. To ground generated responses in retrieved legal documents rather than relying purely on unverified model output.
5. To support multilingual and practical legal assistance in Hindi, English, and Hinglish contexts.
6. To encourage user trust through source references, confidence scoring, and clear disclaimers.

## 4. Related Work and Background

The project sits at the intersection of legal informatics, information retrieval, and human-centered AI. Legal information systems typically rely on either structured databases or document retrieval. Retrieval-augmented approaches are especially useful in domains where factual correctness matters. Rather than generating free-form legal conclusions without evidence, the system retrieves relevant passages first and then synthesizes an answer grounded in those passages.

The use of TF-IDF is historically significant in information retrieval and remains effective in lightweight applications with domain-specific document collections. In this project, TF-IDF is used to rank legal passages based on their similarity to user queries. This is appropriate for a project that emphasizes transparency, low computational cost, and local deployment. More advanced embedding-based or LLM-based retrieval systems could provide richer semantic understanding, but they require greater computational resources and may introduce additional complexity in legal-domain reliability.

The project also aligns with the broader trend of public-interest technology, where software is developed to support civic engagement, rights awareness, and access to essential services. In this sense, NyayaSetu is both a technical artifact and a social-impact prototype.

## 5. System Architecture

### 5.1 Frontend Layer

The frontend is built using React and Vite, with Tailwind CSS for styling. This layer presents a user-friendly interface where citizens can enter legal questions, view answers, review source documents, and navigate between legal categories. The interface is also designed to feel familiar and trustworthy, with a government-portal-inspired aesthetic, intuitive layout, and responsive design.

### 5.2 Backend Layer

The backend is implemented in FastAPI. It exposes REST endpoints for querying the system, retrieving document metadata, managing knowledge-base entries, and accessing query history. FastAPI was chosen because it is lightweight, modern, and suitable for API-driven interaction with web clients and AI components.

### 5.3 Retrieval Engine

The system uses a TF-IDF retrieval engine for document ranking and search. The process includes:

- text chunking of legal documents,
- vectorization of document chunks,
- cosine similarity scoring of user queries against document vectors,
- ranking of top relevant sources,
- synthesis of a user-facing answer using the retrieved text.

This approach is computationally efficient and provides explainable results because the user can see which documents influenced the answer.

### 5.4 Optional AI Enhancement

The architecture supports optional OpenAI or Ollama models. When API credentials or local model infrastructure are available, the system can use the model to generate more natural, context-sensitive answers while still relying on retrieved legal passages as context. This provides a hybrid design where baseline performance remains available even without external AI services.

### 5.5 Knowledge Base and Document Handling

The knowledge base includes documents related to tenant rights, consumer protection, RTI, and welfare schemes. The system is designed so that new content can be added to the corpus, and the retrieval index can be refreshed when documents change. This makes the system extensible and suitable for domain growth.

## 6. Methodology

The methodology of the project follows a simple but effective pipeline:

1. Data collection and curation of legal documents.
2. Preprocessing and segmentation of text into smaller retrieval units.
3. Building a retrieval index with TF-IDF.
4. Accepting a user query in natural language.
5. Ranking relevant passages by similarity.
6. Generating a contextual answer with source citations.
7. Returning follow-up questions to guide the user toward more complete information.

This methodology emphasizes retrieval quality, transparency, and user trust. The answer generation is grounded in document content rather than model imagination. In legal contexts, this is particularly important because unsupported claims can be harmful or misleading.

## 7. Implementation Details

The implementation uses a modular structure with clear separation between frontend, backend, retrieval logic, and configuration. The backend is organized around a FastAPI application that exposes endpoints such as /query, /documents, and /history. The retrieval layer encapsulates vectorization and similarity scoring. The frontend communicates with the backend using HTTP requests and displays the answers and citations in a structured manner.

Key implementation characteristics include:

- support for multiple languages including Hindi, English, and Hinglish,
- follow-up question generation based on issue category,
- local document indexing for offline or restricted environments,
- source-aware answer synthesis,
- privacy-conscious handling of information and local session storage.

The project reflects a strong emphasis on practical engineering discipline: modular APIs, clear separation of concerns, and user-focused design decisions.

## 8. Evaluation and Discussion

A formal benchmark dataset for legal assistance systems is difficult to define because the field combines factual retrieval, user interface quality, legal interpretability, and ethical sensitivity. However, the project can still be evaluated in terms of several qualitative and functional dimensions.

### 8.1 Retrieval Effectiveness

The TF-IDF approach is effective for short and medium-length domain queries where document overlap is high. Because the knowledge base is curated and focused, the retrieval engine can surface relevant legal passages with reasonable sensitivity to terms such as “tenant deposit,” “consumer complaint,” or “PM-Kisan.”

### 8.2 Usability

The frontend design lowers the barrier to use by reducing technical complexity and highlighting clear legal information categories. This supports accessibility for non-technical users, especially when the target audience includes citizens seeking everyday legal help.

### 8.3 Trust and Transparency

One of the most important design features is the inclusion of source information and confidence-based results. Unlike opaque systems that provide only final answers, NyayaSetu visibly connects the response to relevant documents. This transparency is essential in any legal assistance system because it helps users understand the basis of the answer.

### 8.4 Operational Flexibility

The system can function in offline TF-IDF mode or in optional AI-enhanced mode. This flexibility reduces dependence on a single infrastructure path and allows the project to remain useful in environments with limited connectivity or limited API access.

## 9. Ethical Considerations and Limitations

The project is designed for legal awareness and information support, not legal representation. It is important to state clearly that the system provides general information and cannot substitute for advice from a licensed lawyer. This is particularly relevant because legal matters may involve jurisdiction-specific interpretation, documentation requirements, and fact-sensitive analysis.

The system should therefore be treated as an educational and guidance-oriented assistant rather than a definitive legal authority. It is also constrained by the quality and scope of the underlying knowledge base. If relevant documents are missing, incomplete, or outdated, retrieval quality and answer quality will decrease.

## 10. Future Work

The project has multiple pathways for future improvement:

- integration of multilingual voice input,
- support for OCR and scanned-document processing,
- more robust semantic retrieval using embeddings,
- stronger legal-document referencing and citation formatting,
- case-history tracking and personalized legal guidance,
- broader coverage of state-specific laws and regulatory documents,
- user feedback loops to improve answer quality.

A stronger future version could include domain-aware legal verification, cross-document reasoning, and integration with trusted legal institutions. Such improvements would bring the system closer to a dependable civic technology platform.

## 11. Conclusion

NyayaSetu demonstrates a practical and socially relevant application of AI-driven legal information retrieval. By combining a modern web interface with a retrieval-based legal assistant, the project creates a usable platform for citizens seeking answers to common legal and public-service questions. The system is particularly valuable because it emphasizes grounded responses, transparency, and accessibility rather than unverified automation.

The project contributes to the growing field of legal technology by showing how retrieval-augmented systems can be used to improve public access to legal information in an understandable and ethically responsible way. It is best viewed as a bridge between citizens and legal knowledge, supporting awareness and informed decision-making while acknowledging the limits of digital legal guidance.

## References

1. FastAPI Documentation. FastAPI. https://fastapi.tiangolo.com/
2. React Documentation. React. https://react.dev/
3. Vite Documentation. Vite. https://vite.dev/
4. scikit-learn Documentation. TfidfVectorizer and cosine similarity. https://scikit-learn.org/
5. Indian Consumer Protection framework and legal awareness materials.
6. Right to Information Act, 2005 and related public-information guidance.
7. Indian tenancy and rental rights documentation used in the project corpus.
8. Government scheme eligibility and citizen-service material used for public welfare guidance.

## Appendix A: Project Summary

Project name: NyayaSetu

Type: Legal assistance and retrieval-based question answering system

Core technologies:
- React
- Vite
- Tailwind CSS
- FastAPI
- Python
- TF-IDF retrieval
- Optional OpenAI/Ollama integration

Core objective:
To help citizens access legal information and public-rights guidance in an accessible, evidence-based, and user-friendly manner.
