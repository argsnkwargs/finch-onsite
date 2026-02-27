#!/usr/bin/env python3
"""Test script for transcription formatting."""

from transcription_service import format_transcription

# Test 1: JSON array format
test1 = '''[
  {"speaker": "John", "text": "Hello, what happened?"},
  {"speaker": "Sarah", "text": "I was hit by a car at the intersection."},
  {"speaker": "John", "text": "Were you injured?"},
  {"speaker": "Sarah", "text": "Yes, I have pain in my left leg and shoulder."}
]'''

print("=" * 60)
print("Test 1: JSON Array Format")
print("=" * 60)
print("Input:")
print(test1)
print("\nFormatted Output:")
print(format_transcription(test1))

# Test 2: Concatenated JSON objects
test2 = '''{"speaker": "Officer", "text": "I'm filing a report about the accident."}
{"speaker": "Claimant", "text": "The defendant ran a red light."}
{"speaker": "Officer", "text": "I see, and were there witnesses?"}
{"speaker": "Claimant", "text": "Yes, a woman in the blue car nearby."}'''

print("\n" + "=" * 60)
print("Test 2: Concatenated JSON Objects")
print("=" * 60)
print("Input:")
print(test2)
print("\nFormatted Output:")
print(format_transcription(test2))

# Test 3: Different field names
test3 = '''[
  {"name": "Doctor", "message": "You have a fractured rib."},
  {"name": "Patient", "message": "How long will it take to heal?"},
  {"name": "Doctor", "message": "About 6-8 weeks with rest."}
]'''

print("\n" + "=" * 60)
print("Test 3: Alternative Field Names (name/message)")
print("=" * 60)
print("Input:")
print(test3)
print("\nFormatted Output:")
print(format_transcription(test3))

# Test 4: Plain text (fallback)
test4 = "This is plain text, not JSON at all."

print("\n" + "=" * 60)
print("Test 4: Plain Text Fallback")
print("=" * 60)
print("Input:")
print(test4)
print("\nFormatted Output:")
print(format_transcription(test4))
