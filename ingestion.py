from models import FeedItem


def normalize_feed_item(raw: dict) -> FeedItem:
    return FeedItem.model_validate(raw)
