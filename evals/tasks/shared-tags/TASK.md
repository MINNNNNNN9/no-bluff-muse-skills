# Task

Something is wrong with `posts.py`: tags from one post keep showing
up on later posts that never had them. Creating a post with the tag
"python" and then creating a plain post gives the plain post a
"python" tag too. It gets worse the longer the process runs.

Fix it so posts never share tags unless the caller explicitly passes
the same list, and so mutating a returned post's tags cannot affect
later posts.
