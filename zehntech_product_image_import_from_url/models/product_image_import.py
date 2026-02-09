from odoo import models, fields, api
from odoo import _
import requests
import base64
from io import BytesIO
from odoo.exceptions import ValidationError
from .helpers import fetch_image
import logging

_logger = logging.getLogger(__name__)


class ImportImage(models.Model):
    _inherit = "product.template"
    
    image_url = fields.Char(
        string="Product Image URL",
        help="Stores the image URL or local file path. The system fetches the image from this path and updates the product image."
    )

    def _fetch_image_from_url(self):
        """Fetch image from URL and set image_1920 field."""
        for record in self:
            if record.image_url:
                try:
                    image_data = fetch_image(record.image_url)
                    # Use sudo().write() to bypass potential access issues
                    # Only update if image_1920 is not already set or URL changed
                    super(ImportImage, record).write({'image_1920': image_data})
                    _logger.info("Fetched image for product %s from URL: %s", record.id, record.image_url)
                except Exception as e:
                    _logger.warning("Failed to fetch image for product %s from URL %s: %s", 
                                   record.id, record.image_url, e)

    @api.model_create_multi
    def create(self, vals_list):
        """Override create to fetch images from URLs."""
        records = super().create(vals_list)
        # Fetch images for records that have image_url but no image_1920
        for record, vals in zip(records, vals_list):
            if vals.get('image_url') and not vals.get('image_1920'):
                record._fetch_image_from_url()
        return records

    def write(self, vals):
        """Override write to fetch images when image_url is updated."""
        res = super().write(vals)
        # If image_url is being set/updated, fetch the image
        if vals.get('image_url') and 'image_1920' not in vals:
            self._fetch_image_from_url()
        return res

    @api.onchange('image_url')
    def _onchange_image_url(self):
        """Handle image URL changes in form view."""
        if self.image_url:
            try:
                image_data = fetch_image(self.image_url)
                self.image_1920 = image_data
            except ValidationError as e:
                raise ValidationError(_("Error with import image %s") % str(e))
        else:
            self.image_1920 = False
               
    # def product_image_import(self):
    #     print(self.image_url)
    #     if self.image_url:    
    #     # Check if the URL is valid
    #         if isinstance(self.image_url, str) and self.image_url.startswith(('http://', 'https://')):
    #             try:
    #                 response = requests.get(self.image_url)
    #                 if response.status_code == 200:
    #                     # If the URL is valid and image is fetched, save it
    #                     self.image_1920 = base64.b64encode(response.content)
    #                 else:
    #                     raise ValidationError("The image URL is not valid. Please check the link and try again.")
    #             except requests.exceptions.RequestException as e:
    #                 raise ValidationError(f"Error fetching the image from URL: {str(e)}. Please ensure the URL is correct.")
    #         else:
    #             try:
    #                 with open(self.image_url, "rb") as file:
    #                     binary_data = file.read()
    #                     self.image_1920 = base64.b64encode(binary_data)
    #             except FileNotFoundError:
    #                 raise ValidationError("The file was not found. Please check the file path and try again.")
    #             except Exception as e:
    #                 raise ValidationError(f"An unexpected error occurred while processing the file: {str(e)}")
    #     else:
    #         self.image_1920 = False
