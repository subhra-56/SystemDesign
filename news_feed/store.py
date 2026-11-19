from collections import defaultdict
from typing import Dict, List, Optional
from models import User, Post

# In memory storage of feed, user, network

class UserStore:
    def __init__(self):
        self.user_list: Dict[int, User] = {}

    def save(self, user):
        self.user_list[user.id] = user

class NetworkStore:
    def __init__(self):
        self.follower_graph: Dict[int, set] = defaultdict(set)
        self.following_graph: Dict[int, set] = defaultdict(set)

    def add_follower(self, follower_id, followee_id):
        self.follower_graph[followee_id].add(follower_id)
        self.following_graph[follower_id].add(followee_id)

    def remove_follower(self, follower_id, followee_id):
        self.follower_graph[followee_id].discard(follower_id)
        self.following_graph[follower_id].discard(followee_id)

    def get_followers(self, user_id) -> set[int]:
        return self.follower_graph.get(user_id, set())

    def get_following(self, user_id) -> set[int]:
        return self.following_graph.get(user_id, set())


class PostStore:
    def __init__(self):
        self.posts_by_id: Dict[int, Post] = {}
        self.user_posts: Dict[int, List[int]] = defaultdict(list)

    def save(self, post: Post) -> None:
        self.posts_by_id[post.id] = post
        self.user_posts[post.user_id].append(post.id)

    def get_by_id(self, post_id: int) -> Optional[Post]:
        return self.posts_by_id.get(post_id)

    def get_user_posts(self, user_id: int) -> List[Post]:
        post_ids = self.user_posts.get(user_id, [])
        return [self.posts_by_id[pid] for pid in post_ids if pid in self.posts_by_id]

class FeedStore:
    def __init__(self):
        self.feed_per_user: Dict[int, List[int]] = {}

    def add_to_feed(self, follower_id: int, post_id: int):
        if follower_id not in self.feed_per_user:
            self.feed_per_user[follower_id] = []

        self.feed_per_user[follower_id].append(post_id)

    def get_feed(self, user_id: int) -> List[int]:
        return self.feed_per_user.get(user_id, [])