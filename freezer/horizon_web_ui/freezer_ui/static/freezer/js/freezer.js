(function () {
  'use strict';
  angular.module('hz').controller('DestinationCtrl', function ($scope, $http) {
    $scope.query = '';

    $http.get('http://localhost:8000/freezer_ui/api/clients').
        success(function(data, status, headers, config) {
            $scope.clients = data
        });
    $scope.searchComparator = function (actual, expected) {
        return actual.description.indexOf(expected) > 0
    };
  });


}());
