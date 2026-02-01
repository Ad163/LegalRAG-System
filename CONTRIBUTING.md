# Contributing to LegalRAG System

First off, thank you for considering contributing to LegalRAG! This project aims to build production-grade RAG systems for legal/compliance domains.

## How to Contribute

### Reporting Issues

- **Search first**: Check if the issue already exists
- **Be specific**: Include version, OS, error messages, steps to reproduce
- **Use labels**: Bug, enhancement, documentation, etc.

### Suggesting Enhancements

- **Use cases**: Describe the problem you're solving
- **Examples**: Show how it would work
- **Alternatives**: Mention other approaches you considered

### Pull Requests

1. **Fork** the repository
2. **Create a branch**: `git checkout -b feature/your-feature-name`
3. **Make changes**: Follow code style (see below)
4. **Test**: Ensure tests pass and add new ones if needed
5. **Commit**: Use clear, descriptive messages
6. **Push**: `git push origin feature/your-feature-name`
7. **Create PR**: Describe what and why, link related issues

## Development Setup

```bash
# Clone your fork
git clone https://github.com/Ad163/LegalRAG-System.git
cd LegalRAG-System

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Edit .env with your settings

# Run tests
pytest tests/
```

## Code Style

- **Python**: Follow PEP 8
- **Type hints**: Use where beneficial
- **Docstrings**: Google style for functions/classes
- **Comments**: Explain why, not what
- **Naming**: Descriptive and consistent

Example:
```python
def calculate_confidence(
    retrieval_scores: List[float],
    answer_quality: float
) -> float:
    """
    Calculate confidence score for generated answer.
    
    Args:
        retrieval_scores: List of retrieval scores from search
        answer_quality: Quality score from LLM response analysis
        
    Returns:
        Confidence score between 0 and 1
    """
    # Implementation
```

## Testing

- **Unit tests**: For individual functions
- **Integration tests**: For end-to-end flows
- **Evaluation tests**: For RAG performance metrics

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/unit/test_chunker.py

# Run evaluation
python tests/integration/test_robust_evaluation.py
```

## Areas Needing Help

### High Priority
- **Legal-aware chunking**: Respect document structure (sections, clauses)
- **Confidence calculation**: Better metrics that reflect answer quality
- **Embedding improvements**: Legal-domain embeddings or fine-tuning

### Medium Priority
- **Query expansion**: Handle legal terminology variants
- **Caching layer**: Reduce duplicate processing
- **API documentation**: OpenAPI/Swagger improvements

### Nice to Have
- **More test cases**: Additional legal documents and questions
- **Performance optimization**: Speed improvements
- **Docker compose**: Complete containerization

## Commit Message Format

```
type(scope): short description

Longer description if needed.

Fixes #123
```

**Types**: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`

**Examples**:
- `feat(retrieval): add legal-aware chunking strategy`
- `fix(confidence): adjust weighting for retrieval scores`
- `docs(readme): update quick start instructions`

## Code Review Process

1. **Automated checks**: GitHub Actions will run tests
2. **Maintainer review**: Feedback within 1-3 days
3. **Iteration**: Address comments, push updates
4. **Merge**: Once approved, maintainer will merge

## Questions?

- **Open an issue**: For technical questions
- **Discussions**: For design discussions
- **Email**: johnsavilesh@gmail.com (for sensitive topics)

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

Thank you for helping make LegalRAG better! 🚀
