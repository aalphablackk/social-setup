from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import BrandForm, BrandKnowledgeForm
from .models import Brand, BrandKnowledge


@login_required
def brand_list(request):
    brands = Brand.objects.filter(
        created_by=request.user,
        is_active=True,
    )
    return render(request, "brands/brand_list.html", {"brands": brands})


@login_required
def brand_create(request):
    if request.method == "POST":
        form = BrandForm(request.POST)
        if form.is_valid():
            brand = form.save(commit=False)
            brand.created_by = request.user
            brand.save()
            messages.success(request, f'"{brand.name}" has been created.')
            return redirect("brands:detail", pk=brand.pk)
    else:
        form = BrandForm()

    return render(
        request,
        "brands/brand_form.html",
        {"form": form, "page_title": "Create your brand"},
    )


@login_required
def brand_detail(request, pk):
    brand = get_object_or_404(
        Brand,
        pk=pk,
        created_by=request.user,
    )
    return render(
        request,
        "brands/brand_detail.html",
        {
            "brand": brand,
            "knowledge_count": brand.knowledge.filter(is_active=True).count(),
        },
    )


@login_required
def brand_update(request, pk):
    brand = get_object_or_404(
        Brand,
        pk=pk,
        created_by=request.user,
    )

    if request.method == "POST":
        form = BrandForm(request.POST, instance=brand)
        if form.is_valid():
            form.save()
            messages.success(request, "Your brand profile has been updated.")
            return redirect("brands:detail", pk=brand.pk)
    else:
        form = BrandForm(instance=brand)

    return render(
        request,
        "brands/brand_form.html",
        {
            "form": form,
            "brand": brand,
            "page_title": "Update your brand",
        },
    )


@login_required
def brand_knowledge(request, pk):
    brand = get_object_or_404(
        Brand,
        pk=pk,
        created_by=request.user,
    )
    knowledge = brand.knowledge.filter(is_active=True)
    knowledge_groups = [
        {
            "value": value,
            "label": label,
            "items": knowledge.filter(knowledge_type=value),
        }
        for value, label in BrandKnowledge.KnowledgeType.choices
    ]

    return render(
        request,
        "brands/brand_brain.html",
        {
            "brand": brand,
            "knowledge": knowledge,
            "knowledge_groups": knowledge_groups,
            "knowledge_form": BrandKnowledgeForm(),
        },
    )


@login_required
@require_POST
def brand_knowledge_save(request, pk):
    brand = get_object_or_404(
        Brand,
        pk=pk,
        created_by=request.user,
    )
    form = BrandKnowledgeForm(request.POST)

    if form.is_valid():
        item = form.save(commit=False)
        item.brand = brand
        item.source = BrandKnowledge.Source.USER
        item.save()
        messages.success(request, "Knowledge added to your Brand Brain.")
        return redirect("brands:knowledge", pk=brand.pk)

    knowledge = brand.knowledge.filter(is_active=True)
    knowledge_groups = [
        {
            "value": value,
            "label": label,
            "items": knowledge.filter(knowledge_type=value),
        }
        for value, label in BrandKnowledge.KnowledgeType.choices
    ]
    return render(
        request,
        "brands/brand_brain.html",
        {
            "brand": brand,
            "knowledge": knowledge,
            "knowledge_groups": knowledge_groups,
            "knowledge_form": form,
        },
        status=400,
    )


@login_required
def brand_knowledge_update(request, pk, knowledge_pk):
    brand = get_object_or_404(
        Brand,
        pk=pk,
        created_by=request.user,
    )
    item = get_object_or_404(
        BrandKnowledge,
        pk=knowledge_pk,
        brand=brand,
        is_active=True,
    )

    if request.method == "POST":
        form = BrandKnowledgeForm(request.POST, instance=item)
        if form.is_valid():
            form.save()
            messages.success(request, "Your knowledge entry has been updated.")
            return redirect("brands:knowledge", pk=brand.pk)
    else:
        form = BrandKnowledgeForm(instance=item)

    return render(
        request,
        "brands/brand_knowledge_form.html",
        {"brand": brand, "item": item, "form": form},
    )


@login_required
@require_POST
def brand_knowledge_delete(request, pk, knowledge_pk):
    brand = get_object_or_404(
        Brand,
        pk=pk,
        created_by=request.user,
    )
    item = get_object_or_404(
        BrandKnowledge,
        pk=knowledge_pk,
        brand=brand,
        is_active=True,
    )
    # Preserve the record and its provenance; hide it from the active Brand Brain.
    item.is_active = False
    item.save(update_fields=["is_active", "updated_at"])
    messages.success(request, "The knowledge entry was removed from your active Brand Brain.")
    return redirect("brands:knowledge", pk=brand.pk)
