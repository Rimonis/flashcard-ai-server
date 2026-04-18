# app/services/openai_service.py
"""
OpenAI GPT-4o integration service for AI flashcard generation.

Uses GPT-4o to analyze content and generate flashcards with:
- Intelligent question/answer extraction
- Appropriate tag selection
- Difficulty assessment
- Optional hints and notes
"""

import json
from openai import AsyncOpenAI, OpenAIError
from typing import List, Optional, Dict
from app.config import settings
from app.models.response import GeneratedFlashcard


class OpenAIService:
    """Service for AI flashcard generation using GPT-4o."""

    def __init__(self):
        """Initialize OpenAI client."""
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL
        self.max_tokens = settings.OPENAI_MAX_TOKENS
        self.temperature = settings.OPENAI_TEMPERATURE

    async def generate_flashcards(
        self,
        content: str,
        max_cards: int,
        difficulty: str,
        tags: List[str],
        focus_area: Optional[str] = None
    ) -> List[GeneratedFlashcard]:
        """
        Generate flashcards from content using GPT-4o.

        Args:
            content: Combined text from files and notes
            max_cards: Maximum number of flashcards to generate
            difficulty: Target difficulty level
            tags: Tag IDs to focus on
            focus_area: Optional specific focus area

        Returns:
            List of generated flashcards

        Raises:
            ValueError: If generation fails or response is invalid
        """
        # Build prompt
        prompt = self._build_prompt(content, max_cards, difficulty, tags, focus_area)

        try:
            # Call GPT-4o API
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": self._get_system_message()
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                response_format={"type": "json_object"}  # Force JSON output
            )

            # Extract response
            content_text = response.choices[0].message.content

            # Parse JSON
            parsed_response = json.loads(content_text)

            # Validate and convert to GeneratedFlashcard objects
            flashcards = self._parse_flashcards(parsed_response)

            if not flashcards:
                raise ValueError("No flashcards were generated")

            return flashcards

        except OpenAIError as e:
            raise ValueError(f"OpenAI API error: {str(e)}")
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse AI response as JSON: {str(e)}")
        except Exception as e:
            raise ValueError(f"Flashcard generation failed: {str(e)}")

    def _get_system_message(self) -> str:
        """Get system message for GPT-4o."""
        return """You are an expert educational content creator specialized in creating effective flashcards for spaced repetition learning.

Your task is to analyze the provided content and generate high-quality flashcards that:
1. Test understanding of key concepts, not just memorization
2. Are clear, concise, and unambiguous
3. Follow the principles of effective spaced repetition
4. Match the requested difficulty level and tags
5. Include helpful hints when appropriate

IMPORTANT OUTPUT FORMAT:
You MUST respond with valid JSON in this exact structure:
{
  "flashcards": [
    {
      "front_content": "Question or term (max 200 chars)",
      "back_content": "Answer or definition (max 800 chars)",
      "tag_id": "definition|concept|formula|process|example|qa",
      "difficulty": "easy|medium|hard",
      "hints": ["Optional hint 1", "Optional hint 2"],  // max 5, each max 80 chars
      "notes": "Optional additional context (max 1000 chars)"
    }
  ]
}

Available tags:
- definition: Key terms and their meanings
- concept: Understanding relationships between ideas
- formula: Mathematical/scientific equations
- process: Step-by-step procedures
- example: Specific instances and applications
- qa: Direct question-answer pairs"""

    def _build_prompt(
        self,
        content: str,
        max_cards: int,
        difficulty: str,
        tags: List[str],
        focus_area: Optional[str]
    ) -> str:
        """
        Build the user prompt for GPT-4o.

        Args:
            content: Content to generate flashcards from
            max_cards: Maximum number of cards
            difficulty: Target difficulty
            tags: Focus tags
            focus_area: Optional focus area

        Returns:
            Formatted prompt
        """
        # Truncate content if too long (prevent token limit issues)
        max_content_length = 50000  # ~12,500 tokens
        if len(content) > max_content_length:
            content = content[:max_content_length] + "\n\n[Content truncated...]"

        prompt_parts = [
            f"Generate up to {max_cards} flashcards from the following content:\n",
            "=" * 80,
            content,
            "=" * 80,
            "\nGeneration requirements:",
            f"- Generate UP TO {max_cards} flashcards (fewer is fine if content doesn't support more)",
            f"- Target difficulty: {difficulty}",
            f"- Focus on these card types: {', '.join(tags)}",
        ]

        if focus_area:
            prompt_parts.append(f"- Special focus: {focus_area}")

        prompt_parts.extend([
            "",
            "Guidelines:",
            "- Each flashcard should test ONE specific concept",
            "- Front content: Clear, specific question or term (max 200 chars)",
            "- Back content: Comprehensive answer (max 800 chars)",
            "- Choose the most appropriate tag for each card",
            "- Add hints for harder concepts (max 5 hints, each max 80 chars)",
            "- Add notes for additional context when helpful",
            "",
            "Remember: Quality > Quantity. Generate fewer great flashcards rather than many mediocre ones.",
            "",
            "Respond with ONLY valid JSON in the specified format."
        ])

        return "\n".join(prompt_parts)

    def _parse_flashcards(
        self,
        response: Dict
    ) -> List[GeneratedFlashcard]:
        """
        Parse and validate flashcards from GPT-4o response.

        Args:
            response: Parsed JSON response from GPT-4o

        Returns:
            List of validated GeneratedFlashcard objects

        Raises:
            ValueError: If response format is invalid
        """
        if 'flashcards' not in response:
            raise ValueError("Response missing 'flashcards' field")

        flashcards_data = response['flashcards']

        if not isinstance(flashcards_data, list):
            raise ValueError("'flashcards' must be a list")

        flashcards = []

        for i, card_data in enumerate(flashcards_data, 1):
            try:
                # Validate and truncate fields to limits
                front = card_data.get('front_content', '').strip()[:200]
                back = card_data.get('back_content', '').strip()[:800]
                tag_id = card_data.get('tag_id', 'definition').lower()
                difficulty = card_data.get('difficulty', 'medium').lower()

                # Validate required fields
                if not front:
                    print(f"⚠️ Skipping card {i}: Missing front content")
                    continue
                if not back:
                    print(f"⚠️ Skipping card {i}: Missing back content")
                    continue

                # Validate tag
                valid_tags = {
                    'definition', 'concept', 'formula',
                    'process', 'example', 'qa'
                }
                if tag_id not in valid_tags:
                    print(f"⚠️ Card {i}: Invalid tag '{tag_id}', using 'definition'")
                    tag_id = 'definition'

                # Validate difficulty
                valid_difficulties = {'easy', 'medium', 'hard'}
                if difficulty not in valid_difficulties:
                    print(f"⚠️ Card {i}: Invalid difficulty '{difficulty}', using 'medium'")
                    difficulty = 'medium'

                # Process optional hints (max 5, each max 80 chars)
                hints = card_data.get('hints')
                if hints:
                    if isinstance(hints, list):
                        hints = [h.strip()[:80] for h in hints if h.strip()][:5]
                    else:
                        hints = None

                # Process optional notes (max 1000 chars)
                notes = card_data.get('notes')
                if notes:
                    notes = notes.strip()[:1000] if notes.strip() else None

                # Create flashcard object
                flashcard = GeneratedFlashcard(
                    front_content=front,
                    back_content=back,
                    tag_id=tag_id,
                    difficulty=difficulty,
                    hints=hints,
                    notes=notes
                )

                flashcards.append(flashcard)

            except Exception as e:
                print(f"⚠️ Error parsing card {i}: {str(e)}")
                continue

        return flashcards


# Global OpenAI service instance
openai_service = OpenAIService()
