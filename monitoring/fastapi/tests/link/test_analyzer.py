# fastapi/tests/link/test_analyzer.py
import pytest
from unittest.mock import patch
import logging

# Import the class to test - adjust import path for your structure
from link.analyzer import LinkAnalyzer


class TestLinkAnalyzerExtractLinkInfo:
    """Test the extract_link_info method"""
    
    def test_successful_link_extraction_basic(self):
        """Test successful extraction of basic peering link"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'router1',
                'interface': 'eth0'
            },
            'annotations': {
                'interface_description': 'to_router2_eth1'
            }
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        assert result == "router1:eth0--router2:eth1"
    
    def test_successful_link_extraction_with_hyphen_separator(self):
        """Test extraction with hyphen separator in description"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'ROUTER1',
                'interface': 'ETH0'
            },
            'annotations': {
                'interface_description': 'to-router2-eth1'
            }
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        assert result == "router1:eth0--router2:eth1"
    
    def test_canonical_ordering_endpoint1_smaller(self):
        """Test that endpoints are ordered canonically (smaller first)"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'router1',
                'interface': 'eth0'
            },
            'annotations': {
                'interface_description': 'to_router2_eth1'
            }
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert - router1:eth0 < router2:eth1 alphabetically
        assert result == "router1:eth0--router2:eth1"
    
    def test_canonical_ordering_endpoint2_smaller(self):
        """Test canonical ordering when second endpoint is smaller"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'router2',
                'interface': 'eth1'
            },
            'annotations': {
                'interface_description': 'to_router1_eth0'
            }
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert - Should still be router1:eth0--router2:eth1 (canonical order)
        assert result == "router1:eth0--router2:eth1"
    
    def test_case_insensitive_processing(self):
        """Test that all processing is case insensitive"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'ROUTER1',
                'interface': 'ETH0'
            },
            'annotations': {
                'interface_description': 'TO_ROUTER2_ETH1'
            }
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        assert result == "router1:eth0--router2:eth1"
    
    def test_description_fallback_order(self):
        """Test fallback order for description fields"""
        # Test interface_description (first priority)
        alert1 = {
            'labels': {
                'instance': 'router1',
                'interface': 'eth0',
                'description': 'to_router4_eth3'
            },
            'annotations': {
                'interface_description': 'to_router2_eth1',
                'description': 'to_router3_eth2',
            }
        }
        result1 = LinkAnalyzer.extract_link_info(alert1)
        assert result1 == "router1:eth0--router2:eth1"
        
        # Test annotations.description fallback (second priority)
        alert2 = {
            'labels': {
                'instance': 'router1',
                'interface': 'eth0',
                'description': 'to_router4_eth3'
            },
            'annotations': {
                'description': 'to_router3_eth2',
            }
        }
        result2 = LinkAnalyzer.extract_link_info(alert2)
        assert result2 == "router1:eth0--router3:eth2"
    
    def test_description_from_labels_description(self):
        """Test getting description from labels.description"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'router1',
                'interface': 'eth0',
                'description': 'to_router2_eth1'
            },
            'annotations': {}
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        assert result == "router1:eth0--router2:eth1"
    
    def test_description_from_labels_ifalias(self):
        """Test getting description from labels.ifAlias"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'router1',
                'interface': 'eth0',
                'ifAlias': 'to_router2_eth1'
            },
            'annotations': {}
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        assert result == "router1:eth0--router2:eth1"
    
    def test_complex_interface_names(self):
        """Test with complex interface names containing slashes and numbers"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'router1',
                'interface': 'ge-0/0/1'
            },
            'annotations': {
                'interface_description': 'to_router2_ge-0/0/2'
            }
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        assert result == "router1:ge-0/0/1--router2:ge-0/0/2"
    
    def test_device_names_with_hyphens(self):
        """Test device names containing hyphens"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'core-router-1',
                'interface': 'eth0'
            },
            'annotations': {
                'interface_description': 'to_edge-router-2_eth1'
            }
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        assert result == "core-router-1:eth0--edge-router-2:eth1"


class TestLinkAnalyzerFailureCases:
    """Test cases where link extraction should fail/return None"""
    
    def test_no_peering_pattern_in_description(self):
        """Test when description doesn't match peering pattern"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'router1',
                'interface': 'eth0'
            },
            'annotations': {
                'interface_description': 'uplink to internet'
            }
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        assert result is None
    
    def test_empty_description(self):
        """Test with empty description"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'router1',
                'interface': 'eth0'
            },
            'annotations': {
                'interface_description': ''
            }
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        assert result is None
    
    def test_missing_description_fields(self):
        """Test when all description fields are missing"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'router1',
                'interface': 'eth0'
            },
            'annotations': {}
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        assert result is None
    
    def test_missing_instance_label(self):
        """Test when instance label is missing"""
        # Arrange
        alert = {
            'labels': {
                'interface': 'eth0'
            },
            'annotations': {
                'interface_description': 'to_router2_eth1'
            }
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        assert result == ":eth0--router2:eth1"  # Will work but with empty device
    
    def test_missing_interface_label(self):
        """Test when interface label is missing"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'router1'
            },
            'annotations': {
                'interface_description': 'to_router2_eth1'
            }
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        assert result == "router1:--router2:eth1"  # Will work but with empty interface
    
    def test_missing_labels_completely(self):
        """Test when labels section is missing"""
        # Arrange
        alert = {
            'annotations': {
                'interface_description': 'to_router2_eth1'
            }
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        assert result == ":--router2:eth1"
    
    def test_missing_annotations_completely(self):
        """Test when annotations section is missing"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'router1',
                'interface': 'eth0'
            }
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        assert result is None
    
    def test_empty_alert_object(self):
        """Test with completely empty alert"""
        # Arrange
        alert = {}
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        assert result is None
    
    def test_malformed_peering_pattern(self):
        """Test with malformed peering patterns"""
        test_cases = [
            'to_router2',  # Missing interface
            'to_',  # Missing both device and interface
            'router2_eth1',  # Missing 'to_' prefix
            'to-',  # Missing device and interface with hyphen
            'TO_ROUTER2_',  # Missing interface
        ]
        
        for description in test_cases:
            alert = {
                'labels': {
                    'instance': 'router1',
                    'interface': 'eth0'
                },
                'annotations': {
                    'interface_description': description
                }
            }
            
            result = LinkAnalyzer.extract_link_info(alert)
            assert result is None, f"Should return None for description: {description}"


class TestLinkAnalyzerLogging:
    """Test logging behavior"""
    
    @patch('link.analyzer.logger')
    def test_logging_successful_analysis(self, mock_logger):
        """Test logging for successful link analysis"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'router1',
                'interface': 'eth0'
            },
            'annotations': {
                'interface_description': 'to_router2_eth1'
            }
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        assert result == "router1:eth0--router2:eth1"
        
        # Verify logging calls
        assert mock_logger.info.call_count == 2
        mock_logger.info.assert_any_call("Analyzing: router1:eth0 desc='to_router2_eth1'")
        mock_logger.info.assert_any_call("Generated link ID: router1:eth0--router2:eth1")
    
    @patch('link.analyzer.logger')
    def test_logging_no_peering_pattern(self, mock_logger):
        """Test logging when no peering pattern is found"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'router1',
                'interface': 'eth0'
            },
            'annotations': {
                'interface_description': 'uplink'
            }
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        assert result is None
        
        # Verify logging calls
        assert mock_logger.info.call_count == 2
        mock_logger.info.assert_any_call("Analyzing: router1:eth0 desc='uplink'")
        mock_logger.info.assert_any_call("No peering pattern found")


class TestLinkAnalyzerEdgeCases:
    """Test edge cases and boundary conditions"""
    
    def test_regex_with_numbers_in_names(self):
        """Test regex matching with numbers in device and interface names"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'router1',
                'interface': 'eth0'
            },
            'annotations': {
                'interface_description': 'to_r2d2_ge0/0/1'
            }
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        assert result == "r2d2:ge0/0/1--router1:eth0"  # Canonical ordering
    
    def test_regex_special_characters_in_interface(self):
        """Test regex with special characters in interface names"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'router1',
                'interface': 'eth0'
            },
            'annotations': {
                'interface_description': 'to_router2_ge-0/0/1.100'
            }
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        # Should capture the full interface including VLAN tag
        assert result == "router1:eth0--router2:ge-0/0/1.100"
    
    def test_multiple_matches_in_description(self):
        """Test when description contains multiple potential matches"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'router1',
                'interface': 'eth0'
            },
            'annotations': {
                'interface_description': 'backup to_router2_eth1 primary to_router3_eth2'
            }
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        # Should match the first occurrence
        assert result == "router1:eth0--router2:eth1"
    
    def test_very_long_device_interface_names(self):
        """Test with very long device and interface names"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'very-long-router-name-with-many-segments',
                'interface': 'twenty-five-gigabit-ethernet-0/0/1'
            },
            'annotations': {
                'interface_description': 'to_another-very-long-router-name_hundred-gigabit-ethernet-0/0/1'
            }
        }
        
        # Act
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        expected = "another-very-long-router-name:hundred-gigabit-ethernet-0/0/1--very-long-router-name-with-many-segments:twenty-five-gigabit-ethernet-0/0/1"
        assert result == expected


class TestLinkAnalyzerStaticMethodBehavior:
    """Test that the method behaves correctly as a static method"""
    
    def test_static_method_no_instance_needed(self):
        """Test that method works without class instantiation"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'router1',
                'interface': 'eth0'
            },
            'annotations': {
                'interface_description': 'to_router2_eth1'
            }
        }
        
        # Act - Call without instantiating class
        result = LinkAnalyzer.extract_link_info(alert)
        
        # Assert
        assert result == "router1:eth0--router2:eth1"
    
    def test_multiple_calls_no_side_effects(self):
        """Test that multiple calls don't interfere with each other"""
        # Arrange
        alert1 = {
            'labels': {'instance': 'router1', 'interface': 'eth0'},
            'annotations': {'interface_description': 'to_router2_eth1'}
        }
        alert2 = {
            'labels': {'instance': 'router3', 'interface': 'eth2'},
            'annotations': {'interface_description': 'to_router4_eth3'}
        }
        
        # Act
        result1 = LinkAnalyzer.extract_link_info(alert1)
        result2 = LinkAnalyzer.extract_link_info(alert2)
        result1_again = LinkAnalyzer.extract_link_info(alert1)
        
        # Assert
        assert result1 == "router1:eth0--router2:eth1"
        assert result2 == "router3:eth2--router4:eth3"
        assert result1_again == "router1:eth0--router2:eth1"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])