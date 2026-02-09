from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from odoo.tools.misc import file_open
import io
import base64
import csv
from openpyxl import load_workbook
from .helpers import fetch_image


class ImportProduct(models.TransientModel):
    _name = "product.import"
    _description = "Product Import"
    _rec_name = "display_name"

    display_name = fields.Char(string="Name", compute="_compute_display_name")

    def _compute_display_name(self):
        for record in self:
            record.display_name = _("Product Import")

    operation = fields.Selection(
        string='Opreations',
        selection=[('create', 'Create'), ('update', 'Update')],
        help="Select 'Create' to add new products or 'Update' to modify existing ones."
    )
    update_by = fields.Selection(
        string='Update by',
        selection=[('code', 'Internal Reference'), ('id', 'Id')],
        help="Choose the field to identify products when updating: 'Internal Reference' or 'ID'."
    )
    upload_file = fields.Binary(
        string="Upload file",
        attachment=True,
        placeholder="Upload file",
        help="Upload a CSV or Excel file containing product details."
    )
    file_name = fields.Char(
        string="File name",
        readonly=True,
        help="Displays the name of the uploaded file."
    )
    file_type = fields.Selection(
        string="Type",
        selection=[('csv', 'CSV'), ('excel', 'Excel')],
        help="Select the file type: CSV or Excel."
    )

    def action_download_template(self):
        try:
            with file_open(
                'zehntech_product_image_import_from_url/data/Product_Import_Template.xlsx',
                mode='rb'
            ) as file:
                file_content = base64.b64encode(file.read())

            attachment = self.env['ir.attachment'].create({
                'name': 'Product_Import_Template.xlsx',
                'type': 'binary',
                'datas': file_content,
                'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            })

            return {
                'type': 'ir.actions.act_url',
                'url': f'/web/content/{attachment.id}?download=true',
                'target': 'self',
            }

        except FileNotFoundError:
            raise ValidationError(_("Template file not found inside module."))
        except Exception as e:
            raise ValidationError(_("Error reading the template file: %s") % str(e))

    def _read_file_data(self, file_content, file_type):
        """Helper to read CSV or Excel content and return list of dicts."""
        data = []
        columns = []
        
        try:
            if file_type == 'csv':
                # Decode bytes to string
                try:
                    file_str = file_content.decode('utf-8-sig')
                except UnicodeDecodeError:
                    file_str = file_content.decode('latin-1')
                
                f = io.StringIO(file_str)
                reader = csv.DictReader(f)
                
                # Get and clean fieldnames
                if reader.fieldnames:
                    reader.fieldnames = [name.strip() for name in reader.fieldnames]
                    columns = reader.fieldnames
                
                for row in reader:
                    # Filter out empty rows
                    if any(v and str(v).strip() for v in row.values()):
                        data.append(row)
                        
            elif file_type == 'excel':
                wb = load_workbook(filename=io.BytesIO(file_content), read_only=True, data_only=True)
                ws = wb.active
                
                rows = list(ws.iter_rows(values_only=True))
                if not rows:
                    return [], []
                
                # Header row
                header_row = rows[0]
                if not header_row:
                    return [], []
                    
                columns = [str(cell).strip() if cell is not None else "" for cell in header_row]
                
                # Data rows
                for row_values in rows[1:]:
                    # Filter out empty rows
                    if not any(cell is not None and str(cell).strip() for cell in row_values):
                        continue
                        
                    row_dict = {}
                    for i, value in enumerate(row_values):
                        if i < len(columns):
                            row_dict[columns[i]] = value
                    data.append(row_dict)
            
            else:
                 raise ValidationError(_("Unsupported file type. Please upload and select a CSV or Excel file."))

        except Exception as e:
            raise ValidationError(_("The file format is incorrect or corrupted. Please check your data. Error: %s") % str(e))
            
        return data, columns

    def action_import_products(self):
        if not self.upload_file:
            raise ValidationError(_("Please upload a CSV or Excel file!"))
        if not (self.file_name.endswith('.csv') or self.file_name.endswith('.xlsx')):
            raise ValidationError(_("Unsupported file type. Please upload and select a CSV or Excel file."))
        if not self.operation and not self.file_type:
            raise ValidationError(_("Please select a file type and opreation"))
        if not self.file_type:
            raise ValidationError(_("Please select a file type CSV or Excel"))
        if (self.file_name.endswith('.csv') and self.file_type != 'csv') or (self.file_name.endswith('.xlsx') and self.file_type != 'excel'):
            raise ValidationError(_("File type mismatch. Please ensure the uploaded file matches the selected file type."))
        if not self.operation:
            raise ValidationError(_("Please select an operation Create or Update"))
        if self.operation == "update" and (self.update_by != "code" and self.update_by != "id"):
            raise ValidationError(_("Please select 'Internal Reference' or 'Id' for updating products."))

        file_data = base64.b64decode(self.upload_file)
        print("File length is :  ", len(file_data))
        if not file_data or len(file_data) == 0:
            raise ValidationError(_("The uploaded file is empty. Please upload a valid CSV or Excel file with data."))

        data, data_columns = self._read_file_data(file_data, self.file_type)
        
        if not data:
            raise ValidationError(_("The uploaded file is empty. Please check and upload a valid file."))

        if ('Product Name' not in data_columns) and (self.operation == "create"):
            raise ValidationError(_("Please ensure your file contains a 'Product Name' column."))
            
        if self.operation == "update":
            if self.update_by == "code" and 'Internal Reference' not in data_columns:
                raise ValidationError(_("The 'Internal Reference' column is required for updating products."))
            elif self.update_by == "id" and 'Id' not in data_columns:
                raise ValidationError(_("The 'Id' column is required for updating products."))

        product_model = self.env['product.template']
        batch_Size = 100
        
        if self.operation == 'create':
            records = []
            for idx, row in enumerate(data):
                if 'Product Name' not in data_columns:
                    raise ValidationError(_("The 'Product Name' column is required for Creating product."))
                
                product_name = row.get('Product Name')
                if product_name is None or str(product_name).strip() == "":
                    raise ValidationError(_("Row %d: Product name is required. Please check your file.") % (idx + 1))
                
                row_internal_reference = ""
                if "Internal Reference" in data_columns:
                    raw_ir = row.get("Internal Reference")
                    if raw_ir is not None and str(raw_ir).strip() != "":
                        ir = str(raw_ir).strip()
                        if ir.endswith('.0'):
                             ir = ir[:-2]
                        row_internal_reference = ir
                        
                        IR_exist = self.env['product.template'].search([('default_code', '=', ir)], limit=1)
                        if IR_exist:
                            raise ValidationError(_("Row %d: The Internal Reference '%s' already exists.") % (idx + 1, ir))

                image_url = row.get('Image Url', '')
                image_url = '' if image_url is None or str(image_url).strip() == "" else str(image_url).strip()
                
                barcode = row.get('Barcode', '')
                if barcode is not None:
                     barcode = str(barcode).strip()
                     if barcode.endswith('.0'): 
                         barcode = barcode[:-2]
                else:
                    barcode = ""

                # handle Sales price and cost price
                sales_price = 0.00
                if row.get('Sales Price') is not None and str(row.get('Sales Price')).strip():
                    try:
                        sales_price = float(row.get('Sales Price'))
                    except:
                        sales_price = 0.00
                
                cost = 0.00
                if row.get('Cost') is not None and str(row.get('Cost')).strip():
                    try:
                        cost = float(row.get('Cost'))
                    except:
                        cost = 0.00

                record = {
                    'name': product_name,
                    'image_url': image_url,
                    'list_price': sales_price,
                    'standard_price': cost,
                    'barcode': barcode,
                    'default_code': row_internal_reference
                }

                image_val = row.get('Image Url')
                if image_val is not None and str(image_val).strip():
                    try:
                        # Fetch the image (URL or file)
                        image_data = fetch_image(image_val)
                        record['image_1920'] = image_data
                    except ValidationError as e:
                        raise ValidationError(_("Error with image for product %s: %s") % (product_name, str(e)))
                
                records.append(record)
                if len(records) == batch_Size:
                    product_model.create(records)
                    records = []
            
            if records:
                product_model.create(records)
            
        elif self.operation == 'update':
            updated_products = 0
            update_by_col = ""
            missing_images = []
            missing_products = []
            
            for idx, row in enumerate(data):
                product = None
                record = {}
                
                if self.update_by == 'code':
                    update_by_col = 'Internal Reference'
                    internal_reference = row.get('Internal Reference')
                    
                    if internal_reference is None or str(internal_reference).strip() == "":
                        missing_products.append(idx + 1)
                        continue
                        
                    internal_reference = str(internal_reference).strip()
                    if internal_reference.endswith('.0'):
                        internal_reference = internal_reference[:-2]
                        
                    product = self.env['product.template'].search([('default_code', '=', internal_reference)], limit=1)
                            
                elif self.update_by == 'id':
                    update_by_col = 'Id'
                    id_val = row.get('Id')
                    
                    if id_val is None or str(id_val).strip() == '':
                        missing_products.append(idx + 1)
                        continue
                        
                    try:
                        product_id = int(float(id_val)) # Handle "123.0" strings from Excel
                        product = self.env['product.template'].search([('id', '=', product_id)], limit=1)
                    except ValueError:
                        missing_products.append(idx + 1)
                        continue
                else:
                    raise ValidationError(_("Please select update by Internal Reference or Id"))
                
                if product:
                    image_url = row.get('Image Url')
                    if image_url is not None and str(image_url).strip():
                        image_url = str(image_url).strip()
                        try:
                            image_data = fetch_image(image_url)
                            record.update({
                                'image_1920': image_data,
                                'image_url': image_url,
                            })
                            product.write(record)
                            updated_products += 1
                        except ValidationError as e:
                            # If individual image fetch fails, throw error or track it? 
                            # Original code raised ValidationError immediately
                             raise ValidationError(_("Error with image for product %s: %s") % (product.display_name, str(e)))
                    else:
                        missing_images.append(idx + 1)
                        # We still might want to update product if we had other fields, but this module seems focused on images
                elif self.update_by == 'code':
                    # Original logic raised error if product not found for a specific row?
                    # The original loop had confusing logic: it had an 'else' raising validation error.
                    # But if 'missing_products' is used, we should probably aggregate. 
                    # However, to maintain strict compatibility with original strictness (except the aggregates):
                    # Original code: if not product: raise ValidationError...
                    raise ValidationError(_("Row %d: The product could not be found. Please check if the 'Internal Reference' is correct.") % (idx + 1))
                else:
                    raise ValidationError(_("Row %d: The product could not be found. Please check if the 'Id' is correct.") % (idx + 1))
            
            missing_images_count = len(missing_images)
            mis_Product_count = len(missing_products)
            message = ""

            if updated_products > 0:
                message += _("%d products were successfully updated.") % updated_products

            if missing_images_count:
                message += _("\n %d products were not updated due to missing images.") % missing_images_count

            if mis_Product_count:
                message += _("\n %d products were not updated due to missing %s.") % (int(mis_Product_count), update_by_col)
            
            if not updated_products:
                message = message.lstrip("\n")
                
            notification_type = "success" if updated_products > 0 and not missing_images_count and not mis_Product_count else "warning"
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Success') if notification_type == "success" else _("Warning"),
                    'message': message,
                    'type': notification_type,
                    'sticky': False,
                }
            }

        return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Success'),
                    'message': _('Products imported successfully!'),
                    'type': 'success',
                    'sticky': False,
                }
            }
