from django import forms
from .models import CollectionItem, Collection

class CollectionForm(forms.ModelForm):
    class Meta:
        model = Collection
        fields = ["name"]
        labels = {"name": "Collection name"}

class CollectionItemForm(forms.ModelForm):
    class Meta:
        model = CollectionItem
        fields = [
            "collection",
            "family_favorite",
            "notes"
        ]
        
    def __init__(self, *args, user = None, **kwargs):
        super().__init__(*args, **kwargs)
        
        if user is not None:
            self.fields["collection"].queryset = Collection.objects.filter(
                user = user
            )
        else:
            self.fields["collection"].queryset = Collection.objects.none()

    def clean(self):
        cleaned_data = super().clean()
        collection = cleaned_data.get("collection")
        item_id = self.instance.item_id

        if collection and item_id:
            already_added = CollectionItem.objects.filter(
                collection = collection,
                item_id = item_id
            ).exclude(pk = self.instance.pk)

            if already_added.exists():
                self.add_error(
                    "collection",
                    "This game is already in that collection."
                )

        return cleaned_data
