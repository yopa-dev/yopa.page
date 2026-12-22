import os
import re
import sys
from datetime import datetime

def validate_frontmatter(file_path):
    """
    Parses and validates the YAML frontmatter of a markdown file.
    Does not use external YAML libraries as they may not be available.
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        return [f"Could not read file: {e}"]

    # Match YAML frontmatter (between --- and ---)
    # Using re.MULTILINE to handle potential whitespace before/after markers if needed,
    # but typically it's at the start of the file.
    match = re.match(r'^---\s*\n(.*?)\n---\s*\n', content, re.DOTALL)
    if not match:
        return ["Missing frontmatter or invalid delimiters (expected '---' at start and after frontmatter)"]

    frontmatter_raw = match.group(1)
    errors = []

    # Simple YAML parser for the expected structure
    data = {}
    current_key = None

    for line in frontmatter_raw.splitlines():
        if not line.strip():
            continue

        # Check for list items (e.g., "  - item")
        list_match = re.match(r'^\s*-\s*(.*)', line)
        if list_match:
            if current_key:
                if not isinstance(data.get(current_key), list):
                    data[current_key] = []
                val = list_match.group(1).strip().strip('"').strip("'")
                if val:
                    data[current_key].append(val)
            else:
                errors.append(f"List item found without a preceding key: {line.strip()}")
            continue

        # Check for key-value pairs (e.g., "key: value" or "key:")
        kv_match = re.match(r'^([^:]+):\s*(.*)', line)
        if kv_match:
            current_key = kv_match.group(1).strip()
            val = kv_match.group(2).strip().strip('"').strip("'")
            if val:
                data[current_key] = val
            else:
                # Value is empty, might be start of a list on following lines
                data[current_key] = None
            continue

    # Required fields validation
    required_fields = ['title', 'date', 'author', 'description', 'categories', 'tags']
    for field in required_fields:
        if field not in data:
            errors.append(f"Missing required field: '{field}'")
        else:
            val = data[field]
            if val is None or val == "":
                # It might be None if it was supposed to be a list but had no items
                errors.append(f"Field '{field}' is empty or not properly formatted")
            elif field in ['categories', 'tags']:
                if not isinstance(val, list):
                    errors.append(f"Field '{field}' should be a list (use '  - item' format)")
                elif len(val) == 0:
                    errors.append(f"Field '{field}' is an empty list")

    # Date validation
    if 'date' in data and data['date']:
        date_str = str(data['date'])
        try:
            # datetime.fromisoformat handles YYYY-MM-DD and YYYY-MM-DDTHH:MM:SS+HH:MM
            datetime.fromisoformat(date_str)
        except ValueError:
            errors.append(f"Invalid date format: '{date_str}'. Expected ISO 8601 (e.g., YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS+HH:MM)")

    # Allowed maintenance_status values
    allowed_statuses = {'archived', 'replacement', 'living'}
    status = data.get('maintenance_status')
    if status and status not in allowed_statuses:
        errors.append(
            f"Unknown maintenance_status '{status}'. Expected one of: {', '.join(sorted(allowed_statuses))}"
        )

    # Archived English articles stay accessible and must point to a maintained
    # English replacement. Korean blog articles and replacement links are retired.
    if status == 'archived':
        for field in ['reviewed_at', 'archive_reason', 'replacement_url_en']:
            if not data.get(field):
                errors.append(f"Archived article is missing required field: '{field}'")
        if 'replacement_url_ko' in data:
            errors.append("Archived article uses retired field: 'replacement_url_ko'")
        replacement_patterns = {
            'replacement_url_en': r'^/blog/[^/]+\.html$',
        }
        for field, pattern in replacement_patterns.items():
            if data.get(field) and not re.match(pattern, str(data[field])):
                errors.append(
                    f"Archived article field '{field}' must be a root-relative Hugo ugly URL ending in .html"
                )

    if status == 'replacement':
        for field in ['lastmod', 'reviewed_at', 'replaces_url']:
            if not data.get(field):
                errors.append(f"Replacement article is missing required field: '{field}'")
        if data.get('replaces_url') and not re.match(r'^/blog/[^/]+\.html$', str(data['replaces_url'])):
            errors.append("Replacement article field 'replaces_url' must point to a root-relative archived article URL")
        if data.get('date') and data.get('lastmod'):
            try:
                published = datetime.fromisoformat(str(data['date'])[:10]).date()
                rewritten = datetime.fromisoformat(str(data['lastmod'])[:10]).date()
                if rewritten <= published:
                    errors.append("Replacement article 'lastmod' must be later than its inherited publication date")
            except ValueError:
                pass

    if status == 'living':
        for field in ['lastmod', 'reviewed_at', 'slug']:
            if not data.get(field):
                errors.append(f"Living article is missing required field: '{field}'")
        slug_val = str(data.get('slug') or '')
        if slug_val:
            if not re.match(r'^[a-z0-9]+(?:-[a-z0-9]+)*$', slug_val):
                errors.append(f"Living article 'slug' must be lowercase kebab-case: '{slug_val}'")
            elif re.match(r'^\d{4}-\d{2}-\d{2}-', slug_val):
                errors.append(f"Living article 'slug' must not include a date prefix: '{slug_val}'")
        if data.get('date') and data.get('lastmod'):
            try:
                published = datetime.fromisoformat(str(data['date'])[:10]).date()
                modified = datetime.fromisoformat(str(data['lastmod'])[:10]).date()
                if modified < published:
                    errors.append("Living article 'lastmod' cannot be earlier than its publication date")
            except ValueError:
                pass

    for field in ['lastmod', 'reviewed_at']:
        if field in data and data[field]:
            try:
                datetime.fromisoformat(str(data[field]))
            except ValueError:
                errors.append(f"Invalid {field} format: '{data[field]}'. Expected ISO 8601")

    return errors

def find_korean_blog_articles(blog_dir):
    """Return retired Korean article sources that must not be published."""
    return sorted(filename for filename in os.listdir(blog_dir) if filename.endswith('.ko.md'))


def main():
    blog_dir = 'content/blog'
    if not os.path.exists(blog_dir):
        print(f"Error: Directory {blog_dir} not found.")
        sys.exit(1)

    all_errors = {}
    total_files = 0

    korean_articles = find_korean_blog_articles(blog_dir)
    if korean_articles:
        print("Validation FAILED: Korean blog articles are retired:")
        for filename in korean_articles:
            print(f"  - {filename}")
        sys.exit(1)

    for filename in os.listdir(blog_dir):
        if filename.endswith('.md'):
            total_files += 1
            file_errors = []

            # Filename convention check YYYY-MM-DD-Title.md
            # We'll be slightly flexible with the title part (allowing spaces if they exist, but generally kebab-case)
            if not re.match(r'^\d{4}-\d{2}-\d{2}-.+\.md$', filename):
                file_errors.append(f"Filename does not follow YYYY-MM-DD-Title.md convention: '{filename}'")

            file_path = os.path.join(blog_dir, filename)
            file_errors.extend(validate_frontmatter(file_path))

            if file_errors:
                all_errors[filename] = file_errors

    if all_errors:
        print(f"Validation FAILED: Found errors in {len(all_errors)} out of {total_files} files.")
        for filename, errors in sorted(all_errors.items()):
            print(f"\n[{filename}]")
            for error in errors:
                print(f"  - {error}")
        sys.exit(1)
    else:
        print(f"Validation PASSED: All {total_files} blog posts have valid frontmatter and filenames.")
        sys.exit(0)

if __name__ == '__main__':
    main()
