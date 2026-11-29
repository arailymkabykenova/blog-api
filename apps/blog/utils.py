from django.utils.text import slugify

from apps.blog.constants import DEFAULT_SLUG
from apps.blog.models import Post


def make_unique_slug(title:str,used_slugs:set[str])->str:
    """Make a slug from the title"""
    base_slug:str=slugify(title) or DEFAULT_SLUG
    slug:str=base_slug
    counter:int=2
    while slug in used_slugs:
        slug=f"{base_slug}-{counter}"
        counter+=1
    return slug

def make_unique_post_slug(title:str)->str:
    """Make a slug that no post in the databse"""
    base_slug:str=slugify(title)
    used_slugs:set[str]=set(
        Post.objects.filter(slug__startswith=base_slug).values_list("slug",flat=True)
    )
    return make_unique_slug(title=title,used_slugs=used_slugs)
