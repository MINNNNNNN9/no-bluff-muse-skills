"""Minimal post factory."""


def create_post(title, tags=[]):
    """Create a post dict with the given title and tags."""
    return {
        "title": title,
        "tags": tags,
    }


def add_tag(post, tag):
    """Add a tag to a post in place and return the post."""
    if tag not in post["tags"]:
        post["tags"].append(tag)
    return post
