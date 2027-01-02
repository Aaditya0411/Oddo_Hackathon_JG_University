# Grooming & Reactive Pet Workflow

## Grooming Services
Configure grooming services under **PashuMitra → Configuration → Grooming Services**. Selecting services on a grooming appointment auto-computes `duration_hours`.

## Resource Validation
Grooming appointments require a `grooming_bay` resource (`GB-*`). Veterinary appointments require a `consultation_room` resource (`CR-*`).

## Reactive Pet Handling
1. `pet_is_reactive` is read directly from Core's `pet.pet.is_reactive` (stored Boolean derived from `temperament == 'reactive'`).
2. `requires_special_handling` flags reactive and anxious pets with a warning banner on the appointment form.
3. On create/update/confirm of a grooming appointment for a reactive pet:
   - If no staff or a non-senior groomer is assigned, `_find_available_senior_groomer()` searches active internal users with `pashumitra_is_senior_groomer = True` and `group_pashumitra_groomer` who are available and free of conflicts.
   - Auto-reassigns and records `reassigned_from_id` + posts a chatter audit note.
   - Raises `UserError` if a non-senior groomer is forced when no senior groomer is available.
4. Staff can manually trigger reassignment via **Assign Senior Groomer** (`action_reassign_senior_groomer()`).
