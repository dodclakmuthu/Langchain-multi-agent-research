import pymupdf

from validators import clean_text


def scrape_pdf(data: bytes, max_output_chars: int) -> str:

    text_parts = []
    total_length = 0

    with pymupdf.open(stream=data, filetype="pdf") as document:

        for page in document:

            text = clean_text(page.get_text())

            text_parts.append(text)
            total_length += len(text)

            if total_length >= max_output_chars:
                break

    return " ".join(text_parts)[:max_output_chars]

