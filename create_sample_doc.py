import docx

doc = docx.Document()

doc.add_heading('Translation Studio: Test Document', 0)

doc.add_paragraph('Welcome to the Translation Studio.')

doc.add_heading('1. System Features', level=1)
doc.add_paragraph('This system provides many tools for translators. It uses AI to improve the translation workflow.')
doc.add_paragraph('Features include:')

doc.add_paragraph('• Translation Memory and RAG search', style='List Bullet')
doc.add_paragraph('• Source quality validation', style='List Bullet')
doc.add_paragraph('• Built-in terminology glossaries', style='List Bullet')

doc.add_heading('2. Quality Validation', level=1)
doc.add_paragraph('The quality validation features detect formatting errors, double spaces, and missing punctuation.')
doc.add_paragraph('Here is a test: this sentence has   too many spaces.')

doc.add_heading('3. Financial Summary', level=1)
table = doc.add_table(rows=1, cols=3)
hdr_cells = table.rows[0].cells
hdr_cells[0].text = 'Item'
hdr_cells[1].text = 'Cost'
hdr_cells[2].text = 'Status'

row_cells = table.add_row().cells
row_cells[0].text = 'Software License'
row_cells[1].text = '$100'
row_cells[2].text = 'Active'

row_cells = table.add_row().cells
row_cells[0].text = 'Maintenance'
row_cells[1].text = '$50'
row_cells[2].text = 'Pending'

doc.save('sample_document.docx')
print("Created sample_document.docx")
