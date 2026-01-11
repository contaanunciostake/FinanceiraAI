"""
RAG (Retrieval-Augmented Generation) Service for Financial Knowledge
Provides intelligent context retrieval for enriched AI responses about Brazilian finances.
"""

import os
import hashlib
from datetime import datetime
from typing import List, Dict, Any, Optional

# Optional imports for RAG functionality
try:
    import chromadb
    from chromadb.config import Settings
    from sentence_transformers import SentenceTransformer
    RAG_AVAILABLE = True
except ImportError:
    RAG_AVAILABLE = False
    chromadb = None
    SentenceTransformer = None


class FinancialKnowledgeBase:
    """
    Knowledge base for Brazilian financial information using ChromaDB for vector storage
    and sentence-transformers for embeddings.
    """

    # Categories for financial knowledge
    CATEGORIAS = [
        "imposto_renda",
        "investimentos",
        "iof",
        "isencoes",
        "planejamento",
        "renda_fixa",
        "renda_variavel",
        "fiis",
        "tesouro_direto",
        "previdencia",
        "mercado_brasileiro"
    ]

    def __init__(self, persist_directory: str = None):
        """
        Initialize the knowledge base with ChromaDB and embedding model.

        Args:
            persist_directory: Directory to persist ChromaDB data
        """
        self.available = RAG_AVAILABLE

        if not RAG_AVAILABLE:
            print("RAG not available - chromadb/sentence-transformers not installed")
            self.chroma_client = None
            self.collection = None
            self.embedding_model = None
            self.persist_directory = None
            return

        if persist_directory is None:
            persist_directory = os.path.join(
                os.path.dirname(__file__),
                "..",
                "data",
                "chroma_db"
            )

        self.persist_directory = persist_directory
        os.makedirs(persist_directory, exist_ok=True)

        # Initialize ChromaDB with persistence
        try:
            self.chroma_client = chromadb.Client(Settings(
                chroma_db_impl="duckdb+parquet",
                persist_directory=persist_directory,
                anonymized_telemetry=False
            ))

            # Get or create collection for financial knowledge
            self.collection = self.chroma_client.get_or_create_collection(
                name="financial_knowledge",
                metadata={"description": "Brazilian financial knowledge base"}
            )

            # Initialize embedding model (multilingual for Portuguese support)
            self.embedding_model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
        except Exception as e:
            print(f"Error initializing RAG: {e}")
            self.available = False
            self.chroma_client = None
            self.collection = None
            self.embedding_model = None

    def _generate_id(self, texto: str, categoria: str) -> str:
        """Generate a unique ID for a document based on content hash."""
        content = f"{texto}{categoria}"
        return hashlib.md5(content.encode()).hexdigest()

    def _get_embedding(self, texto: str) -> List[float]:
        """Generate embedding for text using sentence-transformers."""
        if not self.available:
            return []
        embedding = self.embedding_model.encode(texto, convert_to_numpy=True)
        return embedding.tolist()

    def adicionar_conhecimento(
        self,
        texto: str,
        categoria: str,
        fonte: str = None,
        metadados: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Add new knowledge to the database.

        Args:
            texto: The knowledge content
            categoria: Category of the knowledge
            fonte: Source of the information
            metadados: Additional metadata

        Returns:
            Dict with operation result
        """
        if not self.available:
            return {"success": False, "error": "RAG not available - install chromadb and sentence-transformers"}

        if categoria not in self.CATEGORIAS:
            return {
                "success": False,
                "error": f"Categoria invalida. Use uma das: {', '.join(self.CATEGORIAS)}"
            }

        doc_id = self._generate_id(texto, categoria)

        # Check if document already exists
        existing = self.collection.get(ids=[doc_id])
        if existing and existing['ids']:
            return {
                "success": False,
                "error": "Documento ja existe na base de conhecimento",
                "id": doc_id
            }

        # Prepare metadata
        metadata = {
            "categoria": categoria,
            "fonte": fonte or "interno",
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }
        if metadados:
            metadata.update(metadados)

        # Generate embedding
        embedding = self._get_embedding(texto)

        # Add to ChromaDB
        self.collection.add(
            documents=[texto],
            embeddings=[embedding],
            metadatas=[metadata],
            ids=[doc_id]
        )

        return {
            "success": True,
            "id": doc_id,
            "categoria": categoria,
            "message": "Conhecimento adicionado com sucesso"
        }

    def buscar_contexto(
        self,
        query: str,
        top_k: int = 5,
        categoria: str = None,
        threshold: float = 0.3
    ) -> List[Dict[str, Any]]:
        """
        Search for relevant context based on a query.

        Args:
            query: Search query
            top_k: Number of results to return
            categoria: Filter by specific category
            threshold: Minimum similarity threshold

        Returns:
            List of relevant documents with metadata
        """
        if not self.available:
            return []

        # Generate query embedding
        query_embedding = self._get_embedding(query)

        # Build where filter if category specified
        where_filter = None
        if categoria and categoria in self.CATEGORIAS:
            where_filter = {"categoria": categoria}

        # Query ChromaDB
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where_filter,
            include=["documents", "metadatas", "distances"]
        )

        # Format results
        contextos = []
        if results and results['documents'] and results['documents'][0]:
            for i, doc in enumerate(results['documents'][0]):
                # ChromaDB returns L2 distance, convert to similarity
                distance = results['distances'][0][i] if results['distances'] else 0
                similarity = 1 / (1 + distance)  # Convert distance to similarity

                if similarity >= threshold:
                    contextos.append({
                        "texto": doc,
                        "categoria": results['metadatas'][0][i].get('categoria', ''),
                        "fonte": results['metadatas'][0][i].get('fonte', ''),
                        "relevancia": round(similarity, 4),
                        "metadata": results['metadatas'][0][i]
                    })

        return contextos

    def enriquecer_prompt(
        self,
        query: str,
        user_context: Dict[str, Any] = None,
        top_k: int = 5
    ) -> str:
        """
        Enrich a user query with relevant context from the knowledge base.

        Args:
            query: User's question or query
            user_context: Additional context about the user (portfolio, goals, etc.)
            top_k: Number of context documents to include

        Returns:
            Enriched prompt with relevant context
        """
        # Get relevant context
        contextos = self.buscar_contexto(query, top_k=top_k)

        # Build context section
        context_parts = []

        if contextos:
            context_parts.append("=== CONTEXTO FINANCEIRO BRASILEIRO ===")
            for i, ctx in enumerate(contextos, 1):
                context_parts.append(f"\n[{i}] Categoria: {ctx['categoria']}")
                context_parts.append(f"Fonte: {ctx['fonte']}")
                context_parts.append(f"Conteudo: {ctx['texto']}")
                context_parts.append(f"Relevancia: {ctx['relevancia']:.0%}")
            context_parts.append("\n=== FIM DO CONTEXTO ===\n")

        # Add user context if available
        if user_context:
            context_parts.append("\n=== CONTEXTO DO USUARIO ===")
            if user_context.get('patrimonio'):
                context_parts.append(f"Patrimonio: R$ {user_context['patrimonio']:,.2f}")
            if user_context.get('perfil_risco'):
                context_parts.append(f"Perfil de Risco: {user_context['perfil_risco']}")
            if user_context.get('objetivos'):
                context_parts.append(f"Objetivos: {user_context['objetivos']}")
            if user_context.get('investimentos'):
                context_parts.append(f"Investimentos atuais: {user_context['investimentos']}")
            context_parts.append("=== FIM DO CONTEXTO DO USUARIO ===\n")

        # Build final prompt
        enriched_prompt = "\n".join(context_parts) if context_parts else ""
        enriched_prompt += f"\nPergunta do usuario: {query}"

        return enriched_prompt

    def listar_categorias(self) -> List[Dict[str, Any]]:
        """
        List all available categories with document counts.

        Returns:
            List of categories with metadata
        """
        categorias_info = []

        for cat in self.CATEGORIAS:
            # Count documents in this category
            results = self.collection.get(
                where={"categoria": cat},
                include=["metadatas"]
            )
            count = len(results['ids']) if results and results['ids'] else 0

            categorias_info.append({
                "categoria": cat,
                "descricao": self._get_categoria_descricao(cat),
                "documentos": count
            })

        return categorias_info

    def _get_categoria_descricao(self, categoria: str) -> str:
        """Get description for a category."""
        descricoes = {
            "imposto_renda": "Regras de Imposto de Renda sobre investimentos",
            "investimentos": "Informacoes gerais sobre investimentos",
            "iof": "Regras de IOF para operacoes financeiras",
            "isencoes": "Limites e regras de isencao fiscal",
            "planejamento": "Dicas de planejamento financeiro",
            "renda_fixa": "CDB, LCI, LCA e outros produtos de renda fixa",
            "renda_variavel": "Acoes, ETFs e outros produtos de renda variavel",
            "fiis": "Fundos Imobiliarios",
            "tesouro_direto": "Titulos publicos do Tesouro Direto",
            "previdencia": "Previdencia privada e PGBL/VGBL",
            "mercado_brasileiro": "Informacoes sobre o mercado brasileiro"
        }
        return descricoes.get(categoria, "")

    def obter_estatisticas(self) -> Dict[str, Any]:
        """
        Get statistics about the knowledge base.

        Returns:
            Dict with statistics
        """
        total_docs = self.collection.count()
        categorias = self.listar_categorias()

        return {
            "total_documentos": total_docs,
            "categorias": len(self.CATEGORIAS),
            "categorias_utilizadas": sum(1 for c in categorias if c['documentos'] > 0),
            "detalhes_categorias": categorias,
            "modelo_embeddings": "paraphrase-multilingual-MiniLM-L12-v2",
            "persist_directory": self.persist_directory
        }

    def remover_conhecimento(self, doc_id: str) -> Dict[str, Any]:
        """
        Remove a document from the knowledge base.

        Args:
            doc_id: Document ID to remove

        Returns:
            Dict with operation result
        """
        try:
            existing = self.collection.get(ids=[doc_id])
            if not existing or not existing['ids']:
                return {
                    "success": False,
                    "error": "Documento nao encontrado"
                }

            self.collection.delete(ids=[doc_id])
            return {
                "success": True,
                "message": "Documento removido com sucesso"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    def atualizar_conhecimento(
        self,
        doc_id: str,
        texto: str = None,
        categoria: str = None,
        fonte: str = None
    ) -> Dict[str, Any]:
        """
        Update an existing document in the knowledge base.

        Args:
            doc_id: Document ID to update
            texto: New text content
            categoria: New category
            fonte: New source

        Returns:
            Dict with operation result
        """
        try:
            existing = self.collection.get(ids=[doc_id], include=["metadatas", "documents"])
            if not existing or not existing['ids']:
                return {
                    "success": False,
                    "error": "Documento nao encontrado"
                }

            current_doc = existing['documents'][0]
            current_metadata = existing['metadatas'][0]

            # Prepare updates
            new_text = texto if texto else current_doc
            new_metadata = current_metadata.copy()
            new_metadata['updated_at'] = datetime.utcnow().isoformat()

            if categoria and categoria in self.CATEGORIAS:
                new_metadata['categoria'] = categoria
            if fonte:
                new_metadata['fonte'] = fonte

            # Generate new embedding if text changed
            new_embedding = self._get_embedding(new_text) if texto else None

            # Update in ChromaDB
            update_kwargs = {
                "ids": [doc_id],
                "documents": [new_text],
                "metadatas": [new_metadata]
            }
            if new_embedding:
                update_kwargs["embeddings"] = [new_embedding]

            self.collection.update(**update_kwargs)

            return {
                "success": True,
                "id": doc_id,
                "message": "Documento atualizado com sucesso"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    def persist(self) -> bool:
        """Persist the database to disk."""
        try:
            self.chroma_client.persist()
            return True
        except Exception as e:
            print(f"Erro ao persistir base de conhecimento: {e}")
            return False


# Singleton instance for the application
_knowledge_base_instance: Optional[FinancialKnowledgeBase] = None


def get_knowledge_base() -> FinancialKnowledgeBase:
    """Get the singleton instance of FinancialKnowledgeBase."""
    global _knowledge_base_instance
    if _knowledge_base_instance is None:
        _knowledge_base_instance = FinancialKnowledgeBase()
    return _knowledge_base_instance
