You are the lead engineer. Write the plan for the project below. The team will follow your plan exactly, so it must be complete, in the right order, and honest about what can fail.

THE PROJECT
Build a small model that decides which person a name refers to. Input: one target (a name and, when available, affiliations, addresses, co-authors and topics) and a list of 1 to 50 options with the same kinds of fields. Output: a score for each option, and one decision with a confidence. The right person is not always in the list.
Example: target "K. Albertson, Lakeside University Hospital, oncology"; options "Karen S. Albertson, Lakeside Univ. Med. Center", "Kathy Albertson, Harbor Clinic", "Kevin Albertson, no other details".

WHAT WE WANT
- More accurate than Jaro-Winkler, the string distance that we use now, also when Jaro-Winkler is used on every field.
- At least 10 million target-option comparisons in one hour, on one laptop, with no internet and no paid service.
- A confidence that we can trust: a wrong automatic match costs much more than a case that a person must review.
- It must also work for lists that do not come from PubMed, for example a registry of US clinicians with street addresses and specialties.

WHAT WE HAVE
- One laptop with 18 CPU cores, 128 GB of memory and one GPU. One engineer for three weeks.
- A local copy of the PubMed XML files: about 40 million papers, with author names, affiliations as free text, and an ORCID (a personal identifier) for some authors. Some affiliations contain an e-mail address.
- Public files of clinical trial records with the names of investigators, and a public registry of US clinicians with names, addresses, specialties and a provider number.
- Nobody can label data by hand.

MY FIRST IDEA
Take two papers with the same ORCID as a match, and two random authors as a non-match. Make 5 million pairs, split them at random into 80% training and 20% test, fine-tune a transformer on the text of both records, and report the accuracy.

YOUR PLAN
Write at most 1,200 words. Cover: the approach and why, the data and labels, the model, how the decision and the confidence are made, how you will test it and against what, the order of the work with times, the numbers that tell us to continue or stop, and the main risks. Be specific: give numbers, field names and checks, not general advice.
