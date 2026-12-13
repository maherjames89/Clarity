"""Every job Clarity can do. To add one, write a file with a JOB and list it here."""
from . import competitors, events, feasibility, outreach

JOBS = {job.name: job for job in (feasibility.JOB, events.JOB, competitors.JOB, outreach.JOB)}
