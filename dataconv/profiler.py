from typing import Any, Dict, List, Set, Optional
from collections import Counter
import statistics

# data profiler - analyze structure and content of data
# kinda useful for understanding what youre dealing with before processing

class DataProfile:
    """profile of a dataset"""
    def __init__(self):
        self.total_records = 0
        self.total_fields = 0
        self.field_profiles: Dict[str, Any] = {}
        self.duplicate_records = 0
        self.missing_values = {}
        self.data_quality_score = 0.0

    def get_summary(self) -> Dict[str, Any]:
        """get profile summary"""
        return {
            'total_records': self.total_records,
            'total_fields': self.total_fields,
            'duplicate_records': self.duplicate_records,
            'data_quality_score': self.data_quality_score,
            'field_profiles': self.field_profiles,
            'missing_values': self.missing_values
        }


class FieldProfile:
    """profile of a single field"""
    def __init__(self, field_name: str):
        self.field_name = field_name
        self.data_type = None
        self.unique_values = 0
        self.null_count = 0
        self.min_value = None
        self.max_value = None
        self.mean_value = None
        self.median_value = None
        self.mode_value = None
        self.most_common = []  # top values
        self.distinct_count = 0
        self.cardinality = 0.0
        self.values_sample: List[Any] = []
        self.is_numeric = False
        self.is_string = False
        self.is_nullable = False

    def get_summary(self) -> Dict[str, Any]:
        """get field profile summary"""
        return {
            'field': self.field_name,
            'type': self.data_type,
            'unique_values': self.unique_values,
            'null_count': self.null_count,
            'is_numeric': self.is_numeric,
            'is_nullable': self.is_nullable,
            'most_common': self.most_common[:5],
            'cardinality': round(self.cardinality, 2) if self.cardinality else 0,
            'sample': self.values_sample[:3]
        }


class Profiler:
    """analyzes data and generates profile"""
    def __init__(self):
        self.profile = DataProfile()
        self._seen_records = set()  # for duplicate detection (prob will oom on large data lol)

    def profile_dict(self, obj: Dict) -> Dict[str, Any]:
        """profile a single dict"""
        result = {}

        for key, value in obj.items():
            if key not in self.profile.field_profiles:
                self.profile.field_profiles[key] = FieldProfile(key)

            field_prof = self.profile.field_profiles[key]

            # track type
            if isinstance(value, (int, float)):
                field_prof.is_numeric = True
                field_prof.data_type = 'numeric'
                if field_prof.min_value is None or value < field_prof.min_value:
                    field_prof.min_value = value
                if field_prof.max_value is None or value > field_prof.max_value:
                    field_prof.max_value = value
            elif isinstance(value, str):
                field_prof.is_string = True
                field_prof.data_type = 'string'
            elif isinstance(value, bool):
                field_prof.data_type = 'boolean'
            elif isinstance(value, list):
                field_prof.data_type = 'array'
            elif isinstance(value, dict):
                field_prof.data_type = 'object'
            elif value is None:
                field_prof.is_nullable = True
                field_prof.null_count += 1
                continue

            # track sample values
            if len(field_prof.values_sample) < 5:
                field_prof.values_sample.append(value)

            field_prof.unique_values += 1

        self.profile.total_records += 1
        return result

    def profile_list(self, items: List[Dict]) -> DataProfile:
        """profile a list of dicts"""
        # TODO: handle large lists better, this is inefficient for millions of rows
        self.profile.total_records = len(items)
        self.profile.total_fields = len(items[0].keys()) if items else 0

        value_counts: Dict[str, Counter] = {}

        for item in items:
            if isinstance(item, dict):
                # check for duplicates (naive implementation lol)
                # if len(self._seen_records) < 10000:  # limit tracking to avoid memory issues
                #     item_key = str(sorted(item.items()))
                #     if item_key in self._seen_records:
                #         self.profile.duplicate_records += 1
                #     self._seen_records.add(item_key)

                self.profile_dict(item)

                # track value frequencies
                for key, value in item.items():
                    if key not in value_counts:
                        value_counts[key] = Counter()
                    if value is not None:
                        value_counts[key][value] += 1

        # calculate stats
        for key, field_prof in self.profile.field_profiles.items():
            if key in value_counts:
                # get most common values
                most_common = value_counts[key].most_common(3)
                field_prof.most_common = [val for val, count in most_common]
                field_prof.distinct_count = len(value_counts[key])
                field_prof.cardinality = field_prof.distinct_count / max(self.profile.total_records, 1)

        # calculate quality score (very arbitrary lol)
        # basically: fewer nulls = better
        total_values = self.profile.total_records * self.profile.total_fields
        null_values = sum(f.null_count for f in self.profile.field_profiles.values())
        if total_values > 0:
            self.profile.data_quality_score = round((1 - null_values / total_values) * 100, 1)
        else:
            self.profile.data_quality_score = 0.0

        return self.profile

    def profile(self, data: Any) -> DataProfile:
        """profile data (handles lists and dicts)"""
        if isinstance(data, list):
            return self.profile_list(data)
        elif isinstance(data, dict):
            if 'items' in data and isinstance(data['items'], list):
                return self.profile_list(data['items'])
            elif 'data' in data and isinstance(data['data'], list):
                return self.profile_list(data['data'])
            else:
                self.profile_dict(data)
                return self.profile
        return self.profile


def quick_profile(data: Any) -> Dict[str, Any]:
    """quickly profile data and return summary"""
    profiler = Profiler()
    profile = profiler.profile(data)
    return profile.get_summary()


def compare_profiles(profile1: DataProfile, profile2: DataProfile) -> Dict[str, Any]:
    """compare two data profiles"""
    # eh this is basic but better than nothing
    return {
        'record_count_diff': profile2.total_records - profile1.total_records,
        'field_count_diff': profile2.total_fields - profile1.total_fields,
        'quality_score_change': profile2.data_quality_score - profile1.data_quality_score,
        'duplicate_diff': profile2.duplicate_records - profile1.duplicate_records
    }
