
import csv
import io

from django.shortcuts import render, redirect
from django.db.models import Sum, Q
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from .models import Book, Member, Loan


# Home Page
@login_required
def home(request):
    total_books = Book.objects.aggregate(
        total=Sum('quantity')
    )['total'] or 0

    total_members = Member.objects.count()

    issued_books = Loan.objects.filter(
        is_returned=False
    ).count()

    recent_books = Book.objects.order_by('-id')[:5]

    context = {
        'total_books': total_books,
        'total_members': total_members,
        'issued_books': issued_books,
        'recent_books': recent_books,
    }

    return render(request, 'home.html', context)


# Books Page with Search Functionality
@login_required
def books_list(request):
    search_query = request.GET.get('q', '')

    books = Book.objects.filter(
        Q(title__icontains=search_query) |
        Q(author__icontains=search_query)
    )

    return render(request, 'books.html', {
        'books': books,
        'search_query': search_query
    })


# Add New Book
@login_required
def add_book(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        author = request.POST.get('author')
        isbn = request.POST.get('isbn')
        category = request.POST.get('category')
        quantity = request.POST.get('quantity')

        Book.objects.create(
            title=title,
            author=author,
            isbn=isbn,
            category=category,
            quantity=quantity
        )

        return redirect('books')

    return render(request, 'add_book.html')


# Members Page with Search Functionality
@login_required
def members_list(request):
    search_query = request.GET.get('q', '')

    members = Member.objects.filter(
        Q(name__icontains=search_query) |
        Q(email__icontains=search_query) |
        Q(phone__icontains=search_query)
    )

    return render(request, 'members.html', {
        'members': members,
        'search_query': search_query
    })


# Add New Member
@login_required
def add_member(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        address = request.POST.get('address')

        if Member.objects.filter(email=email).exists():
            return render(request, 'add_member.html', {
                'error': 'This email address is already registered.'
            })

        Member.objects.create(
            name=name,
            email=email,
            phone=phone,
            address=address
        )

        return redirect('members')

    return render(request, 'add_member.html')



# Issue and Return Page
@login_required
def issue_return(request):

    if request.method == 'POST':

        # Return an issued book
        if request.POST.get('action') == 'return':

            loan_id = request.POST.get('loan_id')
            loan = Loan.objects.filter(id=loan_id).first()

            if loan and not loan.is_returned:

                loan.is_returned = True
                loan.return_date = timezone.localdate()
                loan.save()

                loan.book.quantity += 1
                loan.book.save()

            return redirect('issue_return')

        # Issue a new book
        else:
            book_id = request.POST.get('book')
            member_id = request.POST.get('member')

            book = Book.objects.filter(id=book_id).first()
            member = Member.objects.filter(id=member_id).first()

            if not book or not member:
                error = 'Please select a valid book and member.'

            elif book.quantity < 1:
                error = 'This book is currently out of stock.'

            else:
                Loan.objects.create(
                    book=book,
                    member=member
                )

                book.quantity -= 1
                book.save()

                return redirect('issue_return')

    else:
        error = None

    loans = Loan.objects.select_related(
        'book', 'member'
    ).all()

    books = Book.objects.filter(quantity__gt=0)
    members = Member.objects.all()

    return render(request, 'issue_return.html', {
        'loans': loans,
        'books': books,
        'members': members,
        'error': error
    })



# Import Multiple Books Using CSV
@login_required
def import_books(request):
    context = {}

    if request.method == 'POST':
        uploaded_file = request.FILES.get('csv_file')

        if not uploaded_file:
            context['error'] = 'Please select a CSV file.'
            return render(request, 'import_books.html', context)

        if not uploaded_file.name.lower().endswith('.csv'):
            context['error'] = 'Please upload a CSV file only.'
            return render(request, 'import_books.html', context)

        try:
            decoded_file = uploaded_file.read().decode('utf-8-sig')
            reader = csv.DictReader(io.StringIO(decoded_file))

            if reader.fieldnames:
                reader.fieldnames = [
                    header.strip().lower()
                    for header in reader.fieldnames
                ]

            required_columns = [
                'title', 'author', 'isbn', 'category', 'quantity'
            ]

            if not reader.fieldnames or not all(
                column in reader.fieldnames
                for column in required_columns
            ):
                context['error'] = (
                    'CSV file must contain these columns: '
                    'title, author, isbn, category, quantity.'
                )
                return render(request, 'import_books.html', context)

            imported_count = 0
            skipped_count = 0
            seen_isbns = set()

            for row in reader:
                title = (row.get('title') or '').strip()
                author = (row.get('author') or '').strip()
                isbn = (row.get('isbn') or '').strip()
                category = (row.get('category') or '').strip()
                quantity = (row.get('quantity') or '').strip()

                if not all([title, author, isbn, category, quantity]):
                    skipped_count += 1
                    continue

                try:
                    quantity = int(quantity)
                    if quantity < 1:
                        skipped_count += 1
                        continue
                except ValueError:
                    skipped_count += 1
                    continue

                if (
                    isbn in seen_isbns or
                    Book.objects.filter(isbn=isbn).exists()
                ):
                    skipped_count += 1
                    continue

                Book.objects.create(
                    title=title,
                    author=author,
                    isbn=isbn,
                    category=category,
                    quantity=quantity
                )

                seen_isbns.add(isbn)
                imported_count += 1

            context['imported_count'] = imported_count
            context['skipped_count'] = skipped_count

        except UnicodeDecodeError:
            context['error'] = (
                'Unable to read this file. Please save it as a UTF-8 CSV file.'
            )

        except csv.Error:
            context['error'] = 'There was a problem reading the CSV file.'

    return render(request, 'import_books.html', context)
