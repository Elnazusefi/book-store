FEATURED_PUBLISHER_LOGOS = {
    "publisher-1": "images/publishers/cheshmeh.webp",
    "publisher-2": "images/publishers/ney.webp",
    "publisher-3": "images/publishers/mahi.webp",
    "publisher-4": "images/publishers/negah.webp",
    "publisher-5": "images/publishers/moein.webp",
    "publisher-6": "images/publishers/ghoghnoos.webp",
    "publisher-7": "images/publishers/sales.webp",
    "publisher-8": "images/publishers/amoot.webp",
}


def featured_publisher_logo(publisher):
    return FEATURED_PUBLISHER_LOGOS.get(publisher.slug)
