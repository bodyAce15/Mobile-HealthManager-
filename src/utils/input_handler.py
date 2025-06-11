import time
from appium.webdriver.common.mobileby import MobileBy

class InputHandler:
    def __init__(self, driver, element_finder=None):
        """
        Initialize the input handler with the Appium driver and optional element finder
        
        Args:
            driver: Appium WebDriver instance
            element_finder: ElementFinder instance (optional)
        """
        self.driver = driver
        self.element_finder = element_finder
    
    def type_text(self, text, target_element=None):
        """
        Type text into the currently focused element or a specified target element
        
        Args:
            text: The text to type
            target_element: Optional element to type into (if None, uses currently focused)
        
        Returns:
            dict: Success or error information
        """
        if not self.driver:
            return {"error": "No active Appium driver"}
            
        try:
            # If target element is provided, try to click on it first
            if target_element:
                if isinstance(target_element, str):
                    # If target_element is a string identifier, find the element
                    if self.element_finder:
                        element = self.element_finder.find_element(target_element)
                        if not element:
                            return {"error": f"Could not find element: {target_element}"}
                        target_element = element
                    else:
                        return {"error": "Element finder not available to find target element"}
                
                # Click on the element to focus it
                target_element.click()
                time.sleep(0.5)
            
            # Try setValue approaches first
            if target_element:
                result = self._attempt_set_value(target_element, text)
                if result.get("success"):
                    # After successful text input, dismiss keyboard and unfocus
                    self._cleanup_after_input()
                    return result
            
            # If setValue failed or no target element, try keyboard input
            if self._type_with_keyboard(text):
                # After successful text input, dismiss keyboard and unfocus
                self._cleanup_after_input()
                return {"success": True, "method": "keyboard_direct"}
            
            return {"error": "Failed to input text: all methods failed"}
        
        except Exception as e:
            return {"error": f"Error typing text: {str(e)}"}
    
    def _cleanup_after_input(self):
        """
        Clean up after text input by dismissing keyboard and unfocusing elements
        """
        try:
            # Try to dismiss keyboard using platform-specific methods
            self._dismiss_keyboard()
            
            # Try to unfocus the current element by tapping outside
            self._unfocus_element()
            
        except Exception as e:
            print(f"Warning: Error during cleanup after input: {str(e)}")
    
    def _dismiss_keyboard(self):
        """
        Dismiss the keyboard using platform-specific methods
        """
        try:
            if 'platformName' in self.driver.capabilities:
                platform = self.driver.capabilities['platformName'].lower()
                
                if platform == 'ios':
                    # For iOS, try multiple approaches to hide keyboard
                    try:
                        # Method 1: Use Appium's hide_keyboard method
                        self.driver.hide_keyboard()
                        print("Keyboard dismissed using hide_keyboard()")
                        return
                    except Exception as e1:
                        print(f"hide_keyboard() failed: {e1}")
                    
                    try:
                        # Method 2: Tap the "Done" button if visible
                        done_button = self.driver.find_element(MobileBy.ACCESSIBILITY_ID, "Done")
                        if done_button.is_displayed():
                            done_button.click()
                            print("Keyboard dismissed by tapping Done button")
                            return
                    except Exception as e2:
                        print(f"Done button tap failed: {e2}")
                    
                    try:
                        # Method 3: Tap the "Return" key if visible
                        return_key = self.driver.find_element(MobileBy.XPATH, "//XCUIElementTypeKey[@name='Return']")
                        if return_key.is_displayed():
                            return_key.click()
                            print("Keyboard dismissed by tapping Return key")
                            return
                    except Exception as e3:
                        print(f"Return key tap failed: {e3}")
                
                elif platform == 'android':
                    # For Android, try multiple approaches
                    try:
                        # Method 1: Use Appium's hide_keyboard method
                        self.driver.hide_keyboard()
                        print("Keyboard dismissed using hide_keyboard()")
                        return
                    except Exception as e1:
                        print(f"hide_keyboard() failed: {e1}")
                    
                    try:
                        # Method 2: Use back button to dismiss keyboard
                        self.driver.press_keycode(4)  # KEYCODE_BACK
                        print("Keyboard dismissed using back button")
                        return
                    except Exception as e2:
                        print(f"Back button dismissal failed: {e2}")
                    
                    try:
                        # Method 3: Use execute_script with shell command
                        self.driver.execute_script('mobile: shell', {
                            'command': 'input',
                            'args': ['keyevent', 'KEYCODE_BACK']
                        })
                        print("Keyboard dismissed using shell keyevent")
                        return
                    except Exception as e3:
                        print(f"Shell keyevent dismissal failed: {e3}")
        
        except Exception as e:
            print(f"Error dismissing keyboard: {str(e)}")
    
    def _unfocus_element(self):
        """
        Unfocus the currently focused element by tapping outside the keyboard area
        """
        try:
            # Get screen dimensions
            screen_size = self.driver.get_window_size()
            screen_width = screen_size['width']
            screen_height = screen_size['height']
            
            # Calculate a safe area to tap (upper part of screen, away from keyboard)
            # Typically keyboards occupy bottom 1/3 to 1/2 of screen
            safe_tap_x = screen_width // 2
            safe_tap_y = screen_height // 4  # Top quarter of screen
            
            # Perform tap to unfocus
            self.driver.tap([(safe_tap_x, safe_tap_y)], 100)
            print(f"Tapped at ({safe_tap_x}, {safe_tap_y}) to unfocus element")
            
            # Small delay to let the UI settle
            time.sleep(0.3)
            
        except Exception as e:
            print(f"Error unfocusing element: {str(e)}")

    def _attempt_set_value(self, element, text):
        """Try multiple approaches to set text value in element"""
        try:
            # Approach 1: Direct setValue
            try:
                element.set_value(text)
                return {"success": True, "method": "set_value"}
            except Exception as e1:
                print(f"Direct setValue failed: {e1}")
            
            # Approach 2: Clear then setValue
            try:
                try:
                    element.clear()
                except:
                    pass  # Clear might not be supported
                element.set_value(text)
                return {"success": True, "method": "clear_then_set_value"}
            except Exception as e2:
                print(f"Clear+setValue failed: {e2}")
            
            # Approach 3: Click then setValue
            try:
                element.click()
                time.sleep(0.2)
                element.set_value(text)
                return {"success": True, "method": "click_then_set_value"}
            except Exception as e3:
                print(f"Click+setValue failed: {e3}")
            
            # Approach 4: Use execute_script for setting value (iOS specific)
            try:
                if 'platformName' in self.driver.capabilities and self.driver.capabilities['platformName'].lower() == 'ios':
                    self.driver.execute_script('mobile: type', {'elementId': element.id, 'text': text})
                    return {"success": True, "method": "mobile_type_script"}
            except Exception as e4:
                print(f"Execute script mobile:type failed: {e4}")
            
            # Final fallback - sendKeys, but only if everything else failed
            try:
                element.send_keys(text)
                return {"success": True, "method": "send_keys_fallback"}
            except Exception as e5:
                print(f"Even send_keys failed: {e5}")
            
            return {"success": False, "error": "All setValue approaches failed"}
        except Exception as e:
            print(f"Error in setValue attempts: {e}")
            return {"success": False, "error": str(e)}
    
    def _type_with_keyboard(self, text):
        """Attempt to type directly using the keyboard"""
        try:
            # Different approaches for iOS and Android
            if 'platformName' in self.driver.capabilities:
                platform = self.driver.capabilities['platformName'].lower()
                
                if platform == 'ios':
                    # For iOS, we can try tapping individual keyboard keys
                    for char in text:
                        # Try to find and tap the key
                        key_xpath = f"//XCUIElementTypeKey[@name='{char}']"
                        keys = self.driver.find_elements(MobileBy.XPATH, key_xpath)
                        if keys and len(keys) > 0:
                            keys[0].click()
                            time.sleep(0.1)  # Short delay between key presses
                        else:
                            # If key not found, try alternative approaches
                            print(f"Could not find key for '{char}'")
                            return False
                    
                    return True
                else:
                    # For Android, we can try using ADB input text command via execute_script
                    # This is platform-specific and may not work on all devices/emulators
                    try:
                        self.driver.execute_script('mobile: shell', {
                            'command': 'input',
                            'args': ['text', text]
                        })
                        return True
                    except Exception as e:
                        print(f"ADB text input failed: {e}")
                        return False
            
            return False
        except Exception as e:
            print(f"Error with direct keyboard typing: {str(e)}")
            return False 