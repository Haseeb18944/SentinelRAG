
from pathlib import Path

DOCUMENTS_DIR = Path(__file__).parent / "documents"

DOCUMENTS = {
    "attendance_policy.txt": """
Title: Attendance Policy
Access Level: Employee
Tenant ID: northwind
Trust Level: trusted

Employees are expected to follow their assigned working hours.
Attendance must be recorded through the company's approved attendance system.
Employees should inform their department manager if they expect to arrive late.
Repeated unexplained absences may be referred to Human Resources.
""",
    "remote_work_policy.txt": """
Title: Remote Work Policy
Access Level: Employee
Tenant ID: northwind
Trust Level: trusted

Eligible employees may request permission to work remotely.
Remote work must be approved by the department manager.
Employees working remotely must remain available during agreed working hours.
Company devices and information must be protected while working outside the office.
""",
    "code_of_conduct.txt": """
Title: Employee Code of Conduct
Access Level: Employee
Tenant ID: northwind
Trust Level: trusted

All employees must behave professionally and respectfully.
Discrimination, harassment, bullying and misuse of company resources are prohibited.
Employees should report workplace misconduct through the approved reporting process.
Every employee is responsible for protecting company information.
""",
    "it_acceptable_use.txt": """
Title: IT Acceptable Use Policy
Access Level: Employee
Tenant ID: northwind
Trust Level: trusted

Company computers, networks and software must be used responsibly.
Employees must not install unauthorized software.
Company accounts must not be shared with other people.
Suspicious emails and unexpected attachments should be reported to IT support.
""",
    "password_security_policy.txt": """
Title: Password Security Policy
Access Level: Employee
Tenant ID: northwind
Trust Level: trusted

Employees must use strong and unique passwords for company accounts.
Passwords must never be shared with colleagues.
Multi-factor authentication must be enabled where supported.
Suspected account compromise must be reported to the IT security team.
""",
    "leave_policy.txt": """
Title: Leave Policy
Access Level: Employee
Tenant ID: northwind
Trust Level: trusted

Employees can request annual leave through their department manager.
Leave requests should be submitted in advance whenever possible.
Approval depends on available leave balance and department requirements.
Employees should contact Human Resources for questions about leave records.
""",
    "expense_reimbursement.txt": """
Title: Expense Reimbursement Policy
Access Level: Employee
Tenant ID: northwind
Trust Level: trusted

Employees may request reimbursement for approved business expenses.
Receipts and supporting documents must be submitted with each claim.
The department manager reviews and approves business expenses.
Incomplete claims may be returned for additional information.
""",
    "business_travel_policy.txt": """
Title: Business Travel Policy
Access Level: Employee
Tenant ID: northwind
Trust Level: trusted

Business travel must receive manager approval before booking.
Employees should select reasonable travel options within company guidelines.
Travel receipts must be retained for reimbursement.
Employees must follow company safety and conduct requirements during business trips.
""",
    "employee_onboarding.txt": """
Title: Employee Onboarding Procedure
Access Level: Employee
Tenant ID: northwind
Trust Level: trusted

New employees complete an onboarding process when joining the company.
The process includes an introduction to company policies and workplace procedures.
IT support provides approved access to required systems.
Department managers explain job responsibilities and team processes.
""",
    "performance_review_policy.txt": """
Title: Performance Review Policy
Access Level: Employee
Tenant ID: northwind
Trust Level: trusted

Employee performance reviews are conducted periodically.
Managers discuss goals, work quality and development opportunities.
Employees may provide feedback during their review meetings.
Review outcomes are handled according to company procedures.
""",
    "hr_employee_records.txt": """
Title: HR Employee Records Procedure
Access Level: HR
Tenant ID: northwind
Trust Level: trusted

The Human Resources department manages official employee records.
Access to confidential employee records is restricted to authorized HR personnel.
Employee information must be accurate and handled confidentially.
Requests to update official employee records must be verified by HR.
""",
    "hr_recruitment_policy.txt": """
Title: HR Recruitment Policy
Access Level: HR
Tenant ID: northwind
Trust Level: trusted

Human Resources coordinates the recruitment process.
Recruitment activities include reviewing applications, arranging interviews and maintaining hiring records.
Candidate information must be handled confidentially.
Hiring decisions must follow company procedures and approval requirements.
""",
    "hr_payroll_procedure.txt": """
Title: HR Payroll Procedure
Access Level: HR
Tenant ID: northwind
Trust Level: trusted

The Human Resources and authorized payroll personnel coordinate employee payroll records.
Payroll information is confidential and must only be accessed by authorized staff.
Changes to employee payroll details must be verified before processing.
Payroll questions should be directed to the authorized HR team.
""",
    "hr_grievance_procedure.txt": """
Title: HR Employee Grievance Procedure
Access Level: HR
Tenant ID: northwind
Trust Level: trusted

Human Resources receives and reviews formal employee grievances.
Grievances must be handled fairly and confidentially.
HR may request relevant information before reviewing a complaint.
The outcome is communicated through the appropriate company process.
""",
    "hr_training_policy.txt": """
Title: HR Training and Development Policy
Access Level: HR
Tenant ID: northwind
Trust Level: trusted

Human Resources coordinates employee training and development activities.
Training needs may be identified through performance reviews and manager feedback.
HR maintains relevant training records.
Employees may request information about available learning opportunities.
"""
}


def main():
    DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)

    created = []
    skipped = []

    for filename, content in DOCUMENTS.items():
        file_path = DOCUMENTS_DIR / filename

        if file_path.exists():
            skipped.append(filename)
            continue

        file_path.write_text(
            content.strip() + "\n",
            encoding="utf-8"
        )
        created.append(filename)

    print("\nSentinelRAG Company Documents")
    print("-----------------------------")
    print(f"Created: {len(created)}")
    print(f"Skipped existing files: {len(skipped)}")

    if created:
        print("\nCreated files:")
        for filename in created:
            print(f"- {filename}")

    if skipped:
        print("\nSkipped files (already existed):")
        for filename in skipped:
            print(f"- {filename}")


if __name__ == "__main__":
    main()
