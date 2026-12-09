from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import SnippetViewSet, SnippetViewSetGroup

from bakerydemo.breads.models import Country, BreadIngredient, BreadType
from bakerydemo.base.models import People, FooterText

'''
The snippet models are grouped into two admin menus ("Bread Categories" and
"Bakery Misc"), as the removed wagtail.contrib.modeladmin groups did before.
Registering the groups here also registers each model as a snippet, so the
models themselves no longer use the @register_snippet decorator.

To see which icons are available for menus and StreamField block types,
enable the styleguide in settings: INSTALLED_APPS += ['wagtail.contrib.styleguide']
'''


class BreadIngredientViewSet(SnippetViewSet):
    model = BreadIngredient
    search_fields = ('name', )


class BreadTypeViewSet(SnippetViewSet):
    model = BreadType
    search_fields = ('title', )


class BreadCountryViewSet(SnippetViewSet):
    model = Country
    search_fields = ('title', )


class BreadMenuGroup(SnippetViewSetGroup):
    menu_label = 'Bread Categories'
    menu_icon = 'suitcase'
    menu_order = 200  # will put in 3rd place (000 being 1st, 100 2nd)
    items = (BreadIngredientViewSet, BreadTypeViewSet, BreadCountryViewSet)


class PeopleViewSet(SnippetViewSet):
    model = People
    menu_label = 'People'  # ditch this to use verbose_name_plural from model
    icon = 'group'
    list_display = ('first_name', 'last_name', 'job_title', 'thumb_image')
    list_filter = ('job_title', )
    search_fields = ('first_name', 'last_name', 'job_title')


class FooterTextViewSet(SnippetViewSet):
    model = FooterText
    search_fields = ('body',)


class BakeryMenuGroup(SnippetViewSetGroup):
    menu_label = 'Bakery Misc'
    menu_icon = 'cutlery'
    menu_order = 300  # will put in 4th place (000 being 1st, 100 2nd)
    items = (PeopleViewSet, FooterTextViewSet)


register_snippet(BreadMenuGroup)
register_snippet(BakeryMenuGroup)
