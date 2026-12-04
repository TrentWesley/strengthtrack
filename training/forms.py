from decimal import Decimal
from pathlib import PurePath

from django import forms
from django.db.models import Q

from .models import Exercise
from .services import CHECK_NEEDS_VALUES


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


class HistoryFilterForm(forms.Form):
    """Validates the history list's URL parameters. Invalid values are ignored."""

    SORT_CHOICES = (("newest", "Newest first"), ("oldest", "Oldest first"))

    q = forms.CharField(required=False, max_length=100)
    sort = forms.ChoiceField(required=False, choices=SORT_CHOICES)
    exercise = forms.ModelChoiceField(required=False, queryset=Exercise.objects.none())

    def __init__(self, *args, exercises, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["exercise"].queryset = exercises

    def filters(self):
        """The cleaned values, falling back to defaults for invalid fields."""
        self.is_valid()
        data = getattr(self, "cleaned_data", {})
        return {
            "q": data.get("q", "").strip(),
            "sort": data.get("sort") or "newest",
            "exercise": data.get("exercise"),
        }


class TemplateNameForm(forms.Form):
    name = forms.CharField(
        label="Template name",
        max_length=100,
        widget=forms.TextInput(
            attrs={"class": "form-control st-input", "placeholder": "e.g. Push Day"}
        ),
    )


def _cell(inputmode):
    # Text inputs with a numeric keyboard; never type="number" (CLAUDE.md).
    return forms.TextInput(
        attrs={
            "class": "form-control st-cell",
            "inputmode": inputmode,
            "autocomplete": "off",
        }
    )


SETS_ERROR = "Sets must be 1 to 20."
REPS_ERROR = "Reps must be a whole number from 1 to 100."
RPE_ERROR = "RPE must be 1–10 in 0.5 steps."
LOW_HIGH_ERROR = "The low end can’t exceed the high end."


def _int_field(label, low, high, message):
    keys = ("required", "invalid", "min_value", "max_value")
    return forms.IntegerField(
        label=label,
        min_value=low,
        max_value=high,
        error_messages=dict.fromkeys(keys, message),
        widget=_cell("numeric"),
    )


def _rpe_field(label):
    keys = ("invalid", "min_value", "max_value", "max_digits", "max_decimal_places")
    return forms.DecimalField(
        label=label,
        required=False,
        min_value=1,
        max_value=10,
        max_digits=3,
        decimal_places=1,
        error_messages=dict.fromkeys(keys, RPE_ERROR),
        widget=_cell("decimal"),
    )


class TemplateRowForm(forms.Form):
    """One exercise row in the template editor (PRD 9.1)."""

    exercise = forms.ModelChoiceField(
        queryset=Exercise.objects.none(), widget=forms.HiddenInput
    )
    set_count = _int_field("Sets", 1, 20, SETS_ERROR)
    rep_min = _int_field("Reps from", 1, 100, REPS_ERROR)
    rep_max = _int_field("Reps to", 1, 100, REPS_ERROR)
    rpe_min = _rpe_field("RPE from")
    rpe_max = _rpe_field("RPE to")

    def __init__(self, *args, exercises, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["exercise"].queryset = exercises

    def clean_rpe_min(self):
        return self._clean_rpe_step("rpe_min")

    def clean_rpe_max(self):
        return self._clean_rpe_step("rpe_max")

    def _clean_rpe_step(self, name):
        value = self.cleaned_data[name]
        if value is not None and value % Decimal("0.5"):
            raise forms.ValidationError(RPE_ERROR)
        return value

    def clean(self):
        data = super().clean()
        rep_min, rep_max = data.get("rep_min"), data.get("rep_max")
        if rep_min and rep_max and rep_min > rep_max:
            self.add_error("rep_max", LOW_HIGH_ERROR)
        # Only judge the RPE pair when both boxes passed their own checks.
        if "rpe_min" in data and "rpe_max" in data:
            rpe_min, rpe_max = data["rpe_min"], data["rpe_max"]
            if (rpe_min is None) != (rpe_max is None):
                self.add_error("rpe_max", "Fill both RPE boxes or neither.")
            elif rpe_min is not None and rpe_min > rpe_max:
                self.add_error("rpe_max", LOW_HIGH_ERROR)
        return data


class BaseTemplateRowFormSet(forms.BaseFormSet):
    def clean(self):
        if not self.forms:
            raise forms.ValidationError("Add at least one exercise.")
        seen = set()
        for form in self.forms:
            exercise = getattr(form, "cleaned_data", {}).get("exercise")
            if exercise is None:
                continue
            if exercise.pk in seen:
                raise forms.ValidationError(
                    f"{exercise.name} is already in this template."
                )
            seen.add(exercise.pk)


TemplateRowFormSet = forms.formset_factory(
    TemplateRowForm, formset=BaseTemplateRowFormSet, extra=0
)


class WorkoutNameForm(forms.Form):
    name = forms.CharField(max_length=100)


WEIGHT_ERROR = "Weight must be 0 or more (up to 2 decimals)."
DECIMAL_KEYS = ("invalid", "min_value", "max_value", "max_digits", "max_decimal_places")


class AddExerciseForm(forms.Form):
    """The exercise picked for the active workout, limited to ``exercises``."""

    exercise = forms.ModelChoiceField(queryset=None)

    def __init__(self, *args, exercises, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["exercise"].queryset = exercises


class MoveExerciseForm(forms.Form):
    direction = forms.ChoiceField(choices=(("up", "Up"), ("down", "Down")))


class SetFieldForm(forms.Form):
    """Autosave of one set field (PRD 9.1). Weight is in pounds; 0 is allowed
    for bodyweight work. All fields may be blank; checking needs weight and reps."""

    weight = forms.DecimalField(
        required=False,
        min_value=0,
        max_value=Decimal("9999.99"),
        max_digits=6,
        decimal_places=2,
        error_messages=dict.fromkeys(DECIMAL_KEYS, WEIGHT_ERROR),
    )
    reps = forms.IntegerField(
        required=False,
        min_value=1,
        max_value=100,
        error_messages=dict.fromkeys(("invalid", "min_value", "max_value"), REPS_ERROR),
    )
    rpe = forms.DecimalField(
        required=False,
        min_value=1,
        max_value=10,
        max_digits=3,
        decimal_places=1,
        error_messages=dict.fromkeys(DECIMAL_KEYS, RPE_ERROR),
    )

    def clean_rpe(self):
        value = self.cleaned_data["rpe"]
        if value is not None and value % Decimal("0.5"):
            raise forms.ValidationError(RPE_ERROR)
        return value


class EditExerciseForm(forms.Form):
    """One exercise row of a completed workout in edit mode (PRD story 40)."""

    id = forms.IntegerField(required=False, widget=forms.HiddenInput)
    exercise = forms.IntegerField(widget=forms.HiddenInput)
    remove = forms.BooleanField(required=False)


class EditSetForm(SetFieldForm):
    """One set row in edit mode: the autosave rules, plus its exercise row
    (``ex``, the index of that row), the ✓, and the removal mark."""

    id = forms.IntegerField(required=False, widget=forms.HiddenInput)
    ex = forms.IntegerField(min_value=0, widget=forms.HiddenInput)
    done = forms.BooleanField(required=False)
    remove = forms.BooleanField(required=False)
    remove_video = forms.BooleanField(required=False)

    def clean(self):
        data = super().clean()
        if self.errors or not data.get("done") or data.get("remove"):
            return data  # a set marked for removal is deleted, so isn't checked
        if data.get("weight") is None or data.get("reps") is None:
            raise forms.ValidationError(CHECK_NEEDS_VALUES)
        return data


EditExerciseFormSet = forms.formset_factory(EditExerciseForm, extra=0)
EditSetFormSet = forms.formset_factory(EditSetForm, extra=0)


MAX_VIDEO_BYTES = 100 * 1024 * 1024  # 104,857,600 bytes (PRD 9.1)
VIDEO_FORMAT_ERROR = (
    "This video format is not supported. Please upload an MP4 or MOV video "
    "recorded on a modern phone or camera."
)
VIDEO_SIZE_ERROR = "Video must be 100 MB or smaller."


VIDEO_EXTENSIONS = (".mp4", ".mov")
# ISO base media (MP4) and QuickTime (MOV) video brands. Audio-only brands such
# as "M4A " are not accepted.
VIDEO_BRANDS = {
    b"isom",
    b"iso2",
    b"iso3",
    b"iso4",
    b"iso5",
    b"iso6",
    b"mp41",
    b"mp42",
    b"avc1",
    b"M4V ",
    b"qt  ",
}
HEADER_BYTES = 64  # enough for the ftyp box's size, type, and first brands


def has_video_header(head, file_size):
    """True if ``head`` (the file's first bytes) starts with a well-formed
    ``ftyp`` box naming a supported video brand.

    This only checks the container header. It does not prove the codec is
    playable in a given browser or that the rest of the file is intact.
    """
    if len(head) < 16 or head[4:8] != b"ftyp":
        return False
    box_size = int.from_bytes(head[0:4], "big")
    if not 16 <= box_size <= file_size:
        return False
    box = head[: min(box_size, len(head))]
    brands = [box[8:12]] + [box[i : i + 4] for i in range(16, len(box) - 3, 4)]
    return any(brand in VIDEO_BRANDS for brand in brands)


class VideoForm(forms.Form):
    """One set's video upload (PRD story 42, PRD 9.1). The browser's content
    type is never used; the extension, size, and header decide."""

    video = forms.FileField()  # refuses an empty file

    def clean_video(self):
        upload = self.cleaned_data["video"]
        if PurePath(upload.name).suffix.lower() not in VIDEO_EXTENSIONS:
            raise forms.ValidationError(VIDEO_FORMAT_ERROR)
        if upload.size > MAX_VIDEO_BYTES:  # checked before any byte is read
            raise forms.ValidationError(VIDEO_SIZE_ERROR)
        upload.seek(0)
        head = upload.read(HEADER_BYTES)
        upload.seek(0)  # the saved file must start from the first byte
        if not has_video_header(head, upload.size):
            raise forms.ValidationError(VIDEO_FORMAT_ERROR)
        return upload
