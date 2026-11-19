from __future__ import annotations
import time
from models import User, Post
from store import UserStore, NetworkStore, PostStore, FeedStore

CELEB_THRESHOLD = 5

class PostService:
    '''
    Service to post
    '''
    def __init__(self, post_store: PostStore, fanout_service: FanOutService):
        self.post_store = post_store
        self.fanout_service = fanout_service
        self._post_id = 0

    def publish_post(self, user_id, content):
        post = Post(
            id = self._post_id,
            user_id = user_id,
            content = content,
            ts = time.time()
        )

        self._post_id += 1
        self.post_store.save(post)

        # fanout on post
        self.fanout_service.fanout_on_post(post)

class FanOutService:
    def __init__(self, feed_store: FeedStore, network_store: NetworkStore):
        self.feed_store = feed_store
        self.network_store = network_store

    def fanout_on_post(self, post: Post):
        user_id = post.user_id
        followers = self.network_store.get_followers(user_id)

        # if celeb skip fanout
        if len(followers) >= CELEB_THRESHOLD:
            return

        # Regular user: push to all followers
        for follower_id in followers:
            self.feed_store.add_to_feed(follower_id, post.id)


class FeedService:
    '''
    Service for building feed
    '''
    def __init__(self, feed_store: FeedStore, network_store: NetworkStore, post_store: PostStore):
        self.feed_store = feed_store
        self.network_store = network_store
        self.post_store = post_store

    def view_feed(self, user_id):
        # post id for normal following
        post_ids = self.feed_store.get_feed(user_id)

        celebs_following = []
        feed_posts: list[Post] = []
        following_list = self.network_store.get_following(user_id)
        for user in following_list:
            if len(self.network_store.get_followers(user)) >= CELEB_THRESHOLD:
                celebs_following.append(user)

        # Hydrate the regular pushed IDs:
        for post_id in post_ids:
            post = self.post_store.get_by_id(post_id)
            if post and post.user_id in following_list:
                feed_posts.append(post)

        # Add the celebrity posts directly:
        for celeb in celebs_following:
            feed_posts.extend(self.post_store.get_user_posts(celeb))

        # Sort merged list:
        feed_posts.sort(key=lambda p: p.ts, reverse=True)
        return feed_posts


class NetworkService:
    def __init__(self, network_store: NetworkStore):
        self.network_store = network_store

    def follow(self, follower_id, followee_id):
        self.network_store.add_follower(follower_id, followee_id)

    def unfollow(self, follower_id, followee_id):
        self.network_store.remove_follower(follower_id, followee_id)


def main():
    print("=== News Feed System Test Suite ===")

    # 1. Initialize Stores
    user_store = UserStore()
    network_store = NetworkStore()
    post_store = PostStore()
    feed_store = FeedStore()

    # 2. Initialize Services
    fanout_service = FanOutService(feed_store=feed_store, network_store=network_store)
    network_service = NetworkService(network_store=network_store)
    post_service = PostService(post_store=post_store, fanout_service=fanout_service)
    feed_service = FeedService(feed_store=feed_store, network_store=network_store, post_store=post_store)

    # 3. Register Users: Alice (1), Bob (2), Messi (10), Fans (3, 4, 5, 6, 7)
    print("\n1. Seeding Users...")
    user_store.save(User(id=1, name="Alice"))
    user_store.save(User(id=2, name="Bob"))
    user_store.save(User(id=10, name="Messi"))
    for fan_id in range(3, 8):
        user_store.save(User(id=fan_id, name=f"Fan_{fan_id}"))

    # 4. Build Social Network
    print("\n2. Building Social Graph...")
    # Bob follows Alice (Alice will have 1 follower < CELEB_THRESHOLD)
    network_service.follow(follower_id=2, followee_id=1)

    # Bob and 5 other fans follow Messi (Messi will have 6 followers >= CELEB_THRESHOLD)
    network_service.follow(follower_id=2, followee_id=10)
    for fan_id in range(3, 8):
        network_service.follow(follower_id=fan_id, followee_id=10)

    print(f"   Alice's followers count: {len(network_store.get_followers(1))} (< {CELEB_THRESHOLD} -> Regular User)")
    print(f"   Messi's followers count: {len(network_store.get_followers(10))} (>= {CELEB_THRESHOLD} -> Celebrity!)")
    print(f"   Bob is following:        {network_store.get_following(2)}")

    # 5. Regular User Post (Push Model)
    print("\n3. Testing Regular User Post (Alice):")
    post_service.publish_post(user_id=1, content="Alice: Morning coffee!")
    time.sleep(0.01)

    # Verify Alice's post was pushed directly into Bob's feed cache
    bob_pushed_ids = feed_store.get_feed(user_id=2)
    print(f"   Bob's pre-computed FeedStore cache: {bob_pushed_ids}")
    assert len(bob_pushed_ids) == 1, "Alice's post must be pushed into Bob's feed cache!"
    print("   Passed: Alice's post was successfully pushed to Bob's feed cache.")

    # 6. Celebrity Post (Pull Model - Bypass Push)
    print("\n4. Testing Celebrity Post (Messi):")
    post_service.publish_post(user_id=10, content="Messi: World Cup champions!")
    time.sleep(0.01)

    # Verify Messi's post was NOT pushed to Bob's feed cache!
    bob_pushed_ids_after_celeb = feed_store.get_feed(user_id=2)
    print(f"   Bob's FeedStore cache after Messi posts: {bob_pushed_ids_after_celeb}")
    assert len(bob_pushed_ids_after_celeb) == 1, "Celebrity post must NOT be pushed into followers' feed caches!"
    print("   Passed: Celebrity post bypassed push to save write amplification.")

    # 7. Another Regular User Post
    print("\n5. Testing Another Regular Post (Alice):")
    post_service.publish_post(user_id=1, content="Alice: Lunch time coding!")
    time.sleep(0.01)

    # 8. Feed Retrieval (Merge & Sort on Read)
    print("\n6. Testing Feed Retrieval for Bob (User 2):")
    bob_feed = feed_service.view_feed(user_id=2)
    print(f"   Total posts in Bob's feed: {len(bob_feed)}")
    for idx, post in enumerate(bob_feed):
        print(f"     [{idx}] Post ID: {post.id} | Author: {post.user_id} | Content: '{post.content}' | Timestamp: {post.ts}")

    # Assertions
    assert len(bob_feed) == 3, f"Expected 3 posts in Bob's feed, but got {len(bob_feed)}"
    # Check strict chronological order (newest first)
    assert bob_feed[0].content == "Alice: Lunch time coding!", "Newest post must be first!"
    assert bob_feed[1].content == "Messi: World Cup champions!", "Middle post must be Messi's!"
    assert bob_feed[2].content == "Alice: Morning coffee!", "Oldest post must be last!"
    print("   Passed: Pushed posts and pulled celebrity posts correctly merged and sorted newest-to-oldest.")

    # 9. Test Unfollow & Lazy Read Filtering
    print("\n7. Testing Unfollow & Lazy Read-Time Filtering:")
    network_service.unfollow(follower_id=2, followee_id=1)
    bob_following_after = network_store.get_following(user_id=2)
    print(f"   Bob is now following: {bob_following_after}")
    assert 1 not in bob_following_after, "Alice must no longer be in Bob's following set!"

    # Verify Bob's feed now only shows Messi's post (Alice's old posts lazily dropped!)
    bob_feed_after_unfollow = feed_service.view_feed(user_id=2)
    print(f"   Bob's feed after unfollowing Alice (count: {len(bob_feed_after_unfollow)}):")
    for p in bob_feed_after_unfollow:
        print(f"     -> Post ID: {p.id} | Author: {p.user_id} | Content: '{p.content}'")
    assert len(bob_feed_after_unfollow) == 1, "Only Messi's post should remain!"
    assert bob_feed_after_unfollow[0].user_id == 10, "Remaining post must belong to Messi!"
    print("   Passed: Alice's posts were lazily filtered out of Bob's feed in O(1) on read.")

    print("\nAll News Feed system tests passed successfully!")


if __name__ == "__main__":
    main()