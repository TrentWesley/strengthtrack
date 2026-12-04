from django import forms
from django.db.models import Q

from .models import Exercise


class ExerciseForm(forms.ModelForm):
    """Create or edit a custom exercise owned by ``owner``."""

    class Meta:
        model = Exercise
        fields = ("name", "muscle_group", "equipment", "description")

    def __init__(self, *args, owner, **kwargs):
        super().__init__(*args, **kwargs)
        self.owner = owner
        self.fields["muscle_group"].label = "Muscle group"
        self.fields["description"].widget.attrs["rows"] = 3
        self.fields["muscle_group"].choices = [
            ("", "Choose…"),
            *Exercise.MuscleGroup.choices,
        ]
        self.fields["equipment"].choices = [
            ("", "Choose…"),
            *Exercise.Equipment.choices,
        ]
        for name, field in self.fields.items():
            css = (
                "form-select"
                if name in ("muscle_group", "equipment")
                else "form-control"
            )
            field.widget.attrs["class"] = f"{css} st-input"

    def clean_name(self):
        """Reject a name already used by a built-in or by any of the owner's
        exercises (archived ones included, so restoring never clashes)."""
        name = self.cleaned_data["name"].strip()
        clash = (
            Exercise.objects.filter(Q(owner__isnull=True) | Q(owner=self.owner))
            .filter(name__iexact=name)
            .exclude(pk=self.instance.pk)
            .first()
        )
        if clash:
            raise forms.ValidationError(
                f"An exercise named “{clash.name}” already exists."
            )
        return name

    def save(self, commit=True):
        self.instance.owner = self.owner
        return super().save(commit)


class LibraryFilterForm(forms.Form):
    """Validates the library's URL parameters. Invalid values are ignored."""

    SORT_CHOICES = (("az", "Name A–Z"), ("za", "Name Z–A"))

    q = forms.CharField(required=False, max_length=100)
    muscle = forms.ChoiceField(
        required=False, choices=[("", "All muscles"), *Exercise.MuscleGroup.choices]
    )
    equipment = forms.ChoiceField(
        required=False, choices=[("", "All equipment"), *Exercise.Equipment.choices]
    )
    sort = forms.ChoiceField(required=False, choices=SORT_CHOICES)
    archived = forms.BooleanField(required=False)

    def filters(self):
        """The cleaned values, falling back to defaults for invalid fields."""
        self.is_valid()
        data = getattr(self, "cleaned_data", {})
        return {
            "q": data.get("q", "").strip(),
            "muscle": data.get("muscle", ""),
            "equipment": data.get("equipment", ""),
            "sort": data.get("sort") or "az",
            "archived": data.get("archived", False),
        }
