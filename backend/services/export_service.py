"""Export service for generating reports in multiple formats."""
import json
from pathlib import Path
from typing import Dict
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class ExportService:
    """Export analysis results to various formats."""
    
    @staticmethod
    def to_json(data: Dict) -> str:
        """
        Export to JSON format.
        
        Args:
            data: Analysis results
            
        Returns:
            JSON string
        """
        return json.dumps(data, indent=2, ensure_ascii=False)
    
    @staticmethod
    def to_markdown(data: Dict) -> str:
        """
        Export to Markdown format.
        
        Args:
            data: Analysis results
            
        Returns:
            Markdown string
        """
        md = []
        
        # Header
        md.append(f"# Code Review Report: {data.get('project_name', 'Unknown')}")
        md.append(f"\n**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        
        # Project Summary
        md.append("## Project Summary\n")
        md.append(f"- **Total Files Analyzed:** {data.get('total_files', 0)}")
        md.append(f"- **Total Issues:** {data.get('total_issues', 0)}")
        md.append(f"  - 🔴 Critical: {len(data.get('critical_issues', []))}")
        md.append(f"  - 🟠 Major: {len(data.get('major_issues', []))}")
        md.append(f"  - 🟡 Minor: {len(data.get('minor_issues', []))}")
        md.append(f"  - 🔵 Trivial: {len(data.get('trivial_issues', []))}\n")
        
        # Category Breakdown
        if data.get('category_counts'):
            md.append("### Issues by Category\n")
            for cat, count in sorted(data['category_counts'].items()):
                md.append(f"- **{cat.replace('_', ' ').capitalize()}**: {count}")
            md.append("")
        
        # Project Tree (if available)
        if 'project_tree' in data:
            md.append("## Project Structure\n")
            md.append("```")
            md.append(data['project_tree'])
            md.append("```\n")
        
        # Critical Issues
        if data.get('critical_issues'):
            md.append("## 🔴 Critical Issues\n")
            for issue in data['critical_issues']:
                md.append(f"### {issue.get('title', 'Untitled')}")
                md.append(f"**File:** `{issue.get('file', 'unknown')}`")
                md.append(f"**Lines:** {issue.get('lineStart', 0)}-{issue.get('lineEnd', 0)}")
                md.append(f"\n{issue.get('description', 'No description')}\n")
                if issue.get('originalCode') or issue.get('replacementCode'):
                    md.append("**Suggested Change:**")
                    md.append("```diff")
                    if issue.get('originalCode'):
                        for line in issue['originalCode'].split('\n'):
                            if line.strip() or True: md.append(f"- {line}")
                    if issue.get('replacementCode'):
                        for line in issue['replacementCode'].split('\n'):
                            if line.strip() or True: md.append(f"+ {line}")
                    md.append("```\n")
                elif issue.get('suggestion'):
                    md.append("**Suggested Fix:**")
                    md.append(f"```{issue.get('language', '')}")
                    md.append(issue['suggestion'])
                    md.append("```\n")
        
        # Major Issues
        if data.get('major_issues'):
            md.append("## 🟠 Major Issues\n")
            for issue in data['major_issues']:
                md.append(f"### {issue.get('title', 'Untitled')}")
                md.append(f"**File:** `{issue.get('file', 'unknown')}`")
                md.append(f"**Lines:** {issue.get('lineStart', 0)}-{issue.get('lineEnd', 0)}")
                md.append(f"\n{issue.get('description', 'No description')}\n")
        
        # Minor Issues
        if data.get('minor_issues'):
            md.append("## 🟡 Minor Issues\n")
            for issue in data['minor_issues']:
                md.append(f"- **{issue.get('title', 'Untitled')}** in `{issue.get('file', 'unknown')}` (L{issue.get('lineStart', 0)})")
        
        # Trivial Issues
        if data.get('trivial_issues'):
            md.append("\n## 🔵 Trivial Issues\n")
            for issue in data['trivial_issues']:
                md.append(f"- **{issue.get('title', 'Untitled')}** in `{issue.get('file', 'unknown')}` (L{issue.get('lineStart', 0)})")
        
        # File-by-File Review
        md.append("\n## File-by-File Review\n")
        for review in data.get('file_reviews', []):
            md.append(f"### {review.get('file', 'unknown')}")
            md.append(f"\n{review.get('summary', 'No summary')}\n")
            
            if review.get('comments'):
                md.append(f"**Issues Found:** {len(review['comments'])}\n")
        
        return '\n'.join(md)
    
    @staticmethod
    def _build_pdf_bytes(data: Dict) -> bytes:
        """Build PDF bytes in memory to avoid Windows file locks."""
        from io import BytesIO
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER
        from xml.sax.saxutils import escape as xml_escape

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        story = []
        styles = getSampleStyleSheet()

        def safe_p(text):
            if not text:
                return ""
            return xml_escape(str(text))

        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#10b981'),
            spaceAfter=30,
            alignment=TA_CENTER
        )

        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#10b981'),
            spaceAfter=12,
            spaceBefore=12
        )

        project_name = safe_p(data.get('project_name', 'Unknown'))
        story.append(Paragraph("Code Review Report", title_style))
        story.append(Paragraph(f"Project: {project_name}", styles['Normal']))
        story.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
        story.append(Spacer(1, 0.3 * inch))

        summary_data = [
            ['Metric', 'Count'],
            ['Total Files', str(data.get('total_files', 0))],
            ['Total Issues', str(data.get('total_issues', 0))],
            ['Critical Issues', str(len(data.get('critical_issues', [])))],
            ['Major Issues', str(len(data.get('major_issues', [])))],
            ['Minor Issues', str(len(data.get('minor_issues', [])))],
            ['Trivial Issues', str(len(data.get('trivial_issues', [])))]
        ]

        summary_table = Table(summary_data, colWidths=[3 * inch, 2 * inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#10b981')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey)
        ]))

        story.append(summary_table)
        story.append(Spacer(1, 0.3 * inch))

        if data.get('category_counts'):
            story.append(Paragraph("Issues by Category", heading_style))
            cat_data = [['Category', 'Count']]
            for cat, count in sorted(data['category_counts'].items()):
                cat_data.append([cat.replace('_', ' ').capitalize(), str(count)])

            cat_table = Table(cat_data, colWidths=[3 * inch, 2 * inch])
            cat_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#64748b')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)
            ]))
            story.append(cat_table)
            story.append(Spacer(1, 0.5 * inch))

        criticals = data.get('critical_issues', [])
        if criticals:
            story.append(Paragraph("🔴 Critical Issues", heading_style))
            for issue in criticals[:15]:
                title = safe_p(issue.get('title', 'Untitled'))
                file = safe_p(issue.get('file', 'unknown'))
                desc = safe_p(issue.get('description', 'No description'))

                story.append(Paragraph(f"<b>{title}</b>", styles['Normal']))
                story.append(Paragraph(f"File: {file} (L{issue.get('lineStart', 0)}-{issue.get('lineEnd', 0)})", styles['Normal']))
                story.append(Paragraph(desc, styles['Normal']))

                if issue.get('replacementCode'):
                    story.append(Spacer(1, 0.05 * inch))
                    code_data = [[safe_p(issue['replacementCode'])]]
                    code_table = Table(code_data, colWidths=[5 * inch])
                    code_table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8fafc')),
                        ('FONTNAME', (0, 0), (-1, -1), 'Courier'),
                        ('FONTSIZE', (0, 0), (-1, -1), 8),
                        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)
                    ]))
                    story.append(code_table)
                story.append(Spacer(1, 0.15 * inch))

        trivials = data.get('trivial_issues', [])
        if trivials:
            story.append(Paragraph("🔵 Trivial Issues", heading_style))
            for issue in trivials[:15]:
                title = safe_p(issue.get('title', 'Untitled'))
                file = safe_p(issue.get('file', 'unknown'))
                story.append(Paragraph(f"• <b>{title}</b> in {file}", styles['Normal']))
            story.append(Spacer(1, 0.2 * inch))

        doc.build(story)
        pdf_bytes = buffer.getvalue()
        buffer.close()
        return pdf_bytes

    @staticmethod
    def to_pdf(data: Dict, output_path: str) -> str:
        """
        Export to PDF format.

        Args:
            data: Analysis results
            output_path: Path to save PDF

        Returns:
            Path to generated PDF
        """
        try:
            pdf_bytes = ExportService._build_pdf_bytes(data)
            with open(output_path, "wb") as f:
                f.write(pdf_bytes)
            logger.info(f"PDF generated: {output_path}")
            return output_path
        except Exception as e:
            logger.error(f"Failed to generate PDF: {e}")
            raise Exception(f"PDF generation failed: {str(e)}")

    @staticmethod
    def to_pdf_bytes(data: Dict) -> bytes:
        """Return PDF bytes without touching the filesystem."""
        try:
            return ExportService._build_pdf_bytes(data)
        except Exception as e:
            logger.error(f"Failed to generate PDF bytes: {e}")
            raise Exception(f"PDF generation failed: {str(e)}")
